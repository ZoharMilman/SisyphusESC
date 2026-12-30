// SPDX-License-Identifier: GPL-3.0-or-later
//
// One motor channel of the SISYPHUS-A0 board as a circuit model, driven by
// the real AM32 firmware. It replaces Mcu/SITL/sim/motor.c in a scratch copy
// of AM32 (GPL-3.0) and offers the interface in Mcu/SITL/sim/motor.h.
//
// Part values come from board_values.h, which build.py writes from the KiCad
// netlist. Values that are not on the schematic (motor, wires, transistor and
// driver data) are listed in cases.py and passed in through a text file.
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

#include "targets.h"
#include "board_values.h"
#include "motor.h"
#include "sitl.h"
#include "sitl_config.h"

#define PI2 6.283185307179586

extern volatile uint16_t duty_cycle;
extern volatile char armed;
extern uint8_t running;
extern uint32_t desync_happened;
extern uint8_t bemf_timeout_happened;
extern volatile uint32_t current_EXTI_LINE;
extern int16_t actual_current;
extern uint16_t battery_voltage;

// ---------------------------------------------------------------- settings
static struct {
    double t_end, ocv, r_batt, l_batt, c_bank, esr_bank, l_bank, c_mlcc;
    double rds, vf, rd, qg, qrr, vth_trip, t_deglitch, t_trip_delay;
    double t_on, t_off_hs, t_off_ls, t_edge;
    double reg12_set, reg12_drop, reg12_ilim, reg12_uvlo, boot_uvlo;
    double c_boot, c_reg12, rboot_int, i_boot, vf_sch, r_sch;
    double t_stby, t_wake;
    double c_bemf, comp_offset, comp_noise, comp_delay;
    double ina_offset, ina_tau;
    double copies;                        // motors switching in step on the bus
    double short_t, short_r, short_l;     // phase A to B
    double short_kind;                    // 0 phase A-B, 1 phase A to ground
    double stuck_t, unstuck_t, lost_t;
    double trace_t0, trace_t1, trace_wake;  // trace_wake: seconds to record after the first wake-up
    double agg;                           // seconds per statistics line
    double load_step_t, load_step_k, theta0;
    double ring;                          // record the last 0.8 ms before the first lost sync after this time
} P;

static const struct { const char* name; double* p; double def; } params[] = {
#define X(n, d) { #n, &P.n, d }
    X(t_end, 3), X(ocv, 25.2), X(r_batt, 0.02), X(l_batt, 0.5e-6),
    X(c_bank, 6 * 470e-6), X(esr_bank, 0.0035), X(l_bank, 5e-9), X(c_mlcc, 33e-6),
    X(rds, 1.38e-3), X(vf, 0.65), X(rd, 1.5e-3), X(qg, 137e-9), X(qrr, 34e-9),
    X(vth_trip, 0), X(t_deglitch, 4.4e-6), X(t_trip_delay, 0.2e-6),
    X(t_on, 120e-9), X(t_off_hs, 400e-9), X(t_off_ls, 300e-9), X(t_edge, 50e-9),
    X(reg12_set, 12.2), X(reg12_drop, 0.5), X(reg12_ilim, 55e-3), X(reg12_uvlo, 5.4), X(boot_uvlo, 4.9),
    X(c_boot, 0.45e-6), X(c_reg12, 3.3e-6), X(rboot_int, 170), X(i_boot, 225e-6), X(vf_sch, 0.35), X(r_sch, 2.5),
    X(t_stby, 600e-6), X(t_wake, 50e-6),
    X(c_bemf, C_BEMF), X(comp_offset, 0.003), X(comp_noise, 0.003), X(comp_delay, 50e-9),
    X(ina_offset, 0), X(ina_tau, 3.5e-6), X(copies, 1),
    X(short_t, 1e9), X(short_r, 0.01), X(short_l, 0.2e-6), X(short_kind, 0),
    X(stuck_t, 1e9), X(unstuck_t, 1e9), X(lost_t, 1e9),
    X(trace_t0, 1e9), X(trace_t1, 1e9), X(trace_wake, 0), X(agg, 1e-3),
    X(load_step_t, 1e9), X(load_step_k, 0), X(theta0, 0), X(ring, 0),
#undef X
};
static struct { double t, v; } thr[64];
static int n_thr;
static const char* outdir;
static FILE *f_stat, *f_trace, *f_ev;

// sensor snapshot handed to the firmware thread
static sitl_sensors_t sens[2];
static volatile int sens_at;
void sitl_sensors_write(const sitl_sensors_t* in) { const int k = 1 - sens_at; sens[k] = *in; __sync_synchronize(); sens_at = k; }
void sitl_sensors_read(sitl_sensors_t* out) { *out = sens[sens_at]; }

// ---------------------------------------------------------------- state
static struct {
    double i[3], theta, omega, ke;
    double vb, vbank, ibatt, ibank;
    double boot[3], reg12, wake_left;
    double vcmp[3], neutral, vina, isense, vsense;
    double v[3], e[3], isw, ibus, ish;
    bool hs[3], ls[3];                    // transistor really on
    bool cmd_h[3], cmd_l[3];              // processor pins
    double t_h[3], t_l[3];                // time since that pin last changed
    bool g_h[3], g_l[3];                  // driver accepts the command
    double pwm_t[3]; bool pwm_last[3];
    double vds_t[6]; bool latched; double all_low; bool standby;
    double comp_t; unsigned seed;
    int trips;
} S;

static struct {
    double n, t_all, vb, vbmin, vbmax, ib, ibmax, irms[3], ipk, bootmin, regmin, loss, ls_max;
    double comp_edges, tau; int uv_boot, uv_reg, shoot;
} A;
static const double DUTY_FULL = 2000.0;

static void event(const char* fmt, ...)
{
    va_list ap;
    if (!f_ev) return;
    fprintf(f_ev, "%.7f ", sitl_time_ns() * 1e-9);
    va_start(ap, fmt); vfprintf(f_ev, fmt, ap); va_end(ap);
    fputc('\n', f_ev); fflush(f_ev);
}

static void agg_reset(void)
{
    memset(&A, 0, sizeof A);
    A.vbmin = A.bootmin = A.regmin = 1e9; A.vbmax = -1e9;
}

void motor_config_changed(void)
{
    // line-to-line peak back-EMF of a 120 degree trapezoid = 2 ke omega
    S.ke = 60.0 / (PI2 * sitl_cfg.motor.kv) / 2.0;
}

void motor_init(void)
{
    const char* fn = getenv("CHANNEL_CASE");
    outdir = getenv("CHANNEL_OUT");
    for (unsigned k = 0; k < sizeof params / sizeof *params; k++) *params[k].p = params[k].def;
    FILE* f = fn ? fopen(fn, "r") : NULL;
    char name[64]; double a, b;
    char line[200];
    while (f && fgets(line, sizeof line, f)) {
        if (sscanf(line, "throttle %lf %lf", &a, &b) == 2) { thr[n_thr].t = a; thr[n_thr++].v = b; continue; }
        if (sscanf(line, "%63s %lf", name, &a) != 2) continue;
        bool ok = false;
        for (unsigned k = 0; k < sizeof params / sizeof *params; k++)
            if (!strcmp(params[k].name, name)) { *params[k].p = a; ok = true; }
        if (!ok) { fprintf(stderr, "unknown case value %s\n", name); exit(2); }
    }
    if (f) fclose(f);
    if (P.vth_trip == 0) P.vth_trip = 3.3 * R_TRIP_BOT / (R_TRIP_TOP + R_TRIP_BOT);
    char p[400];
    if (outdir) {
        snprintf(p, sizeof p, "%s/stat.csv", outdir); f_stat = fopen(p, "w");
        snprintf(p, sizeof p, "%s/trace.csv", outdir); f_trace = fopen(p, "w");
        snprintf(p, sizeof p, "%s/events.txt", outdir); f_ev = fopen(p, "w");
        fprintf(f_stat, "t,rpm,throttle,duty,running,desync,vb,vbmin,vbmax,ibus,ibusmax,iarms,ibrms,icrms,ipk,"
                        "bootmin,reg12min,loss,isense_mv,am32_current,am32_volts,uvboot,uvreg,shoot,latched,standby,ripple_rms\n");
        fprintf(f_trace, "t,ha,hb,hc,la,lb,lc,va,vb_,vc,ia,ib,ic,vbus,ibus,ba,bb,bc,ca,cb,cc,n,cphase,cout,boota,bootb,bootc,reg12,theta\n");
    }
    motor_config_changed();
    S.vb = S.vbank = P.ocv; S.theta = P.theta0 / (sitl_cfg.motor.poles / 2); S.seed = 1; S.standby = true; S.reg12 = 0;
    agg_reset();
    event("start: battery %.1f V, KV %.0f", P.ocv, (double)sitl_cfg.motor.kv);
}

static double throttle(double t)
{
    double v = 0;
    if (n_thr == 0 || t <= thr[0].t) return 0;
    v = thr[n_thr - 1].v;
    for (int k = 1; k < n_thr; k++)
        if (t < thr[k].t) return thr[k - 1].v + (thr[k].v - thr[k - 1].v) * (t - thr[k - 1].t) / (thr[k].t - thr[k - 1].t);
    return v;
}

// flight controller: one DShot300 frame every 250 us of simulated time
static void send_dshot(double t)
{
    static int fd = -1;
    static struct sockaddr_in to;
    if (fd < 0) {
        fd = socket(AF_INET, SOCK_DGRAM, 0);
        to.sin_family = AF_INET; to.sin_port = htons(sitl_cfg.input_port); to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    }
    if (t >= P.lost_t) return;
    const double th = throttle(t);
    unsigned v = th <= 0 ? 0 : 48 + (unsigned)(th * 1999 + 0.5);
    v <<= 1;
    struct __attribute__((packed)) { uint16_t magic; uint8_t type, len; uint16_t flags, data; } pkt =
        { 0x4453, 2, 4, 0, (uint16_t)((v << 4) | ((v ^ (v >> 4) ^ (v >> 8)) & 0xF)) };
    if (sendto(fd, &pkt, sizeof pkt, 0, (struct sockaddr*)&to, sizeof to) < 0) event("throttle frame not sent");
}

static double trap(double x)
{
    x = fmod(x, PI2); if (x < 0) x += PI2;
    x *= 6 / PI2;                              // 60 degree units
    // flat top for 120 degrees centred on 90 degrees
    if (x < 0.5) return 2 * x;
    if (x < 2.5) return 1;
    if (x < 3.5) return 2 * (3 - x);
    if (x < 5.5) return -1;
    return 2 * (x - 6);
}

// what the six processor pins do now
static void pins(uint64_t now_ns, double dt)
{
    const double dead = sitl_tim1_dead_time_ns() * 1e-9;
    for (int p = 0; p < 3; p++) {
        const bool pwm = sitl_tim1_pwm_out(p, now_ns);
        bool h = false, l = false;
        if (pwm != S.pwm_last[p]) { S.pwm_last[p] = pwm; S.pwm_t[p] = 0; } else S.pwm_t[p] += dt;
        switch (sitl_phase_mode[p]) {
        case SITL_PHASE_PWM: h = pwm && S.pwm_t[p] >= dead; l = !pwm && S.pwm_t[p] >= dead; break;
        case SITL_PHASE_PWM_NOCOMP: h = pwm; break;
        case SITL_PHASE_LOW: l = true; break;
        case SITL_PHASE_BRAKE_PWM: l = !pwm; break;
        default: break;
        }
        if (h != S.cmd_h[p]) { S.cmd_h[p] = h; S.t_h[p] = 0; } else S.t_h[p] += dt;
        if (l != S.cmd_l[p]) { S.cmd_l[p] = l; S.t_l[p] = 0; } else S.t_l[p] += dt;
    }
}

static void driver(double dt)
{
    bool any = false;
    for (int p = 0; p < 3; p++) any |= S.cmd_h[p] || S.cmd_l[p];
    // all six inputs low long enough: standby, and the fault latch opens
    if (!any) {
        S.all_low += dt;
        if (S.all_low > P.t_stby && !S.standby) {
            S.standby = true;
            if (S.latched) event("driver: fault latch opened by standby");
            S.latched = false;
        }
    } else {
        S.all_low = 0;
        if (S.standby) {
            S.standby = false; S.wake_left = P.t_wake;
            const double t = sitl_time_ns() * 1e-9;
            if (P.trace_wake > 0 && t > 0.1) { P.trace_t0 = t; P.trace_t1 = t + P.trace_wake; P.trace_wake = 0; }
        }
    }
    if (S.wake_left > 0) S.wake_left -= dt;
    // gate supply
    const double vset = fmin(P.reg12_set, S.vb - P.reg12_drop);
    double ireg = 0;
    if (!S.standby && S.wake_left <= 0) ireg = fmax(0, fmin(P.reg12_ilim, (vset - S.reg12) / 0.5));
    double isum = 0;
    static double ich_last[3];
    double drop = R_BOOTSUPPLY * (ich_last[0] + ich_last[1] + ich_last[2]);
    for (int p = 0; p < 3; p++) {
        const double sw = S.v[p];
        double ich = (S.reg12 - drop - P.vf_sch - sw - S.boot[p]) / (P.r_sch + R_BOOTSUPPLY);
        const double iint = (S.reg12 - 0.7 - sw - S.boot[p]) / P.rboot_int;
        if (ich < 0) ich = 0;
        ich_last[p] += 0.5 * (ich - ich_last[p]);
        ich = ich_last[p];
        if (iint > 0) { S.boot[p] += iint * dt / P.c_boot; isum += iint; }
        S.boot[p] += ich * dt / P.c_boot; isum += ich;
        S.boot[p] -= (P.i_boot + (S.hs[p] ? S.boot[p] / R_GATE_PULLDOWN : 0)) * dt / P.c_boot;
        if (S.boot[p] < 0) S.boot[p] = 0;
    }
    S.reg12 += (ireg - isum - S.reg12 / 50e3) * dt / P.c_reg12;
    if (S.reg12 < 0) S.reg12 = 0;
    static bool up;                       // gate supply has been up since the last standby
    if (S.standby) up = false; else if (S.reg12 > 0.85 * vset && vset > 8) up = true;
    const bool uv = S.reg12 < P.reg12_uvlo || S.standby || S.wake_left > 0;
    if (uv && any && up) A.uv_reg = 1;
    for (int p = 0; p < 3; p++) {
        const bool bad = S.cmd_h[p] && S.cmd_l[p];          // driver interlock
        if (bad) A.shoot++;
        const bool uvb = S.boot[p] < P.boot_uvlo;
        if (uvb && S.cmd_h[p] && !uv) A.uv_boot = 1;
        const bool gh = S.cmd_h[p] && !bad && !uv && !uvb && !S.latched;
        const bool gl = S.cmd_l[p] && !bad && !uv && !S.latched;
        if (gh != S.g_h[p]) { S.g_h[p] = gh; S.t_h[p] = 0; }
        if (gl != S.g_l[p]) { S.g_l[p] = gl; S.t_l[p] = 0; }
        const bool h = gh ? S.t_h[p] >= P.t_on || S.hs[p] : S.t_h[p] < P.t_off_hs && S.hs[p];
        const bool l = gl ? S.t_l[p] >= P.t_on || S.ls[p] : S.t_l[p] < P.t_off_ls && S.ls[p];
        if (h && !S.hs[p]) S.boot[p] -= P.qg * fmin(1, S.boot[p] / 10) / P.c_boot;
        if (l && !S.ls[p]) S.reg12 -= P.qg * fmin(1, S.reg12 / 10) / P.c_reg12;
        // switching loss, hard side only
        if (h != S.hs[p] && S.i[p] > 0) A.loss += 0.5 * S.vb * S.i[p] * P.t_edge + (h ? P.qrr * S.vb : 0);
        if (l != S.ls[p] && S.i[p] < 0) A.loss += 0.5 * S.vb * -S.i[p] * P.t_edge + (l ? P.qrr * S.vb : 0);
        S.hs[p] = h; S.ls[p] = l;
        if (h && l) A.shoot += 1000000;
        // drain-source monitor
        const double vh = h ? S.vb - S.v[p] : 0, vl = l ? S.v[p] : 0;
        S.vds_t[p] = vh > P.vth_trip ? S.vds_t[p] + dt : 0;
        S.vds_t[p + 3] = vl > P.vth_trip ? S.vds_t[p + 3] + dt : 0;
        if (!S.latched && (S.vds_t[p] > P.t_deglitch + P.t_trip_delay || S.vds_t[p + 3] > P.t_deglitch + P.t_trip_delay)) {
            S.latched = true; S.trips++;
            event("driver: overcurrent trip on phase %c, ia %.0f ib %.0f ic %.0f A", 'A' + p, S.i[0], S.i[1], S.i[2]);
        }
    }
    A.bootmin = fmin(A.bootmin, fmin(S.hs[0] ? S.boot[0] : 99, fmin(S.hs[1] ? S.boot[1] : 99, S.hs[2] ? S.boot[2] : 99)));
    if (up) A.regmin = fmin(A.regmin, S.reg12);
}

static double ishort, imot[3];

static void power(double dt, double t)
{
    const double R = sitl_cfg.motor.resistance;
    const double L = sitl_cfg.motor.inductance - sitl_cfg.motor.mutual_inductance;
    const double th = S.theta * (sitl_cfg.motor.poles / 2);
    double shp[3];
    for (int p = 0; p < 3; p++) { shp[p] = trap(th + p * PI2 / 3); S.e[p] = S.ke * S.omega * shp[p]; }
    // leg voltages. S.i is the leg current out of the switch node
    bool tied[3]; double loss = 0, ibus = 0, ilow = 0;
    for (int p = 0; p < 3; p++) {
        const double i = S.i[p];
        tied[p] = true;
        if (S.hs[p]) { S.v[p] = S.vb - P.rds * i; loss += P.rds * i * i; ibus += i; }
        else if (S.ls[p]) { S.v[p] = -P.rds * i; loss += P.rds * i * i; ilow += i; }
        else if (i > 0) { S.v[p] = -P.vf - P.rd * i; loss += i * (P.vf + P.rd * i); ilow += i; }
        else if (i < 0) { S.v[p] = S.vb + P.vf - P.rd * i; loss -= i * (P.vf - P.rd * i); ibus += i; }
        else tied[p] = false;
    }
    double vs = 0; int n = 0;
    for (int p = 0; p < 3; p++) if (tied[p]) { vs += S.v[p] - R * imot[p] - S.e[p]; n++; }
    vs = n ? vs / n : 0.5 * S.vb;
    for (int pass = 0; pass < 3; pass++) for (int p = 0; p < 3; p++) if (!tied[p]) {
        const double v = S.e[p] + vs;
        S.v[p] = v;
        if (v > S.vb + P.vf || v < -P.vf) {
            S.v[p] = v > S.vb ? S.vb + P.vf : -P.vf;
            vs = (vs * n + S.v[p] - S.e[p]) / (n + 1); n++; tied[p] = true;
        }
    }
    if (n < 2) for (int p = 0; p < 3; p++) if (!tied[p]) S.v[p] = S.e[p] + vs;
    double sum = 0; int free_n = 0;
    for (int p = 0; p < 3; p++) {
        if (tied[p] && n >= 2) imot[p] += (S.v[p] - R * imot[p] - S.e[p] - vs) / L * dt; else imot[p] = 0;
        sum += imot[p]; free_n += tied[p] && n >= 2;
    }
    if (free_n) for (int p = 0; p < 3; p++) if (tied[p]) imot[p] -= sum / free_n;
    if (t >= P.short_t) {
        const double vx = P.short_kind == 0 ? S.v[0] - S.v[1] : S.v[0];
        ishort += (vx - P.short_r * ishort) / P.short_l * dt;
    }
    for (int p = 0; p < 3; p++) {
        double i = imot[p];
        if (p == 0) i += ishort;
        if (p == 1 && P.short_kind == 0) i -= ishort;
        // a body diode stops at zero current
        if (!S.hs[p] && !S.ls[p] && S.i[p] * i < 0) {
            if (t < P.short_t) imot[p] = 0; else ishort = p == 0 ? -imot[0] : p == 1 ? imot[1] : ishort;
            i = 0;
        }
        S.i[p] = i;
    }
    A.loss += loss * dt;
    S.isw = ibus;
    S.ibus += (ibus - S.ibus) * fmin(1, dt / 200e-9);
    // battery, wires, capacitor bank, ceramic capacitors
    const double vn = S.vbank + P.esr_bank * (S.ibatt - S.ibank);
    S.ibatt += (P.ocv - P.r_batt * S.ibatt - vn) / P.l_batt * dt;
    S.ibank += (vn - S.vb) / P.l_bank * dt;
    S.vbank += (S.ibatt - S.ibank) / P.c_bank * dt;
    S.vb += (S.ibank - P.copies * S.isw) / P.c_mlcc * dt;
    // rotor
    double tq = 0;
    for (int p = 0; p < 3; p++) tq += S.ke * shp[p] * imot[p];
    double k = sitl_cfg.motor.load_k_omega2;
    if (t >= P.load_step_t) k = P.load_step_k;
    const double fr = sitl_cfg.motor.static_friction, w = S.omega;
    double net = tq - k * w * fabs(w) - sitl_cfg.motor.damping * w;
    if (fabs(w) < 0.5 && fabs(net) < fr) { S.omega = 0; net = 0; }
    else net -= fr * ((fabs(w) < 0.5 ? net : w) > 0 ? 1 : -1);
    S.omega += net / sitl_cfg.motor.inertia * dt;
    if (w * S.omega < 0 && fabs(w) >= 0.5) S.omega = 0;
    if (t >= P.stuck_t && t < P.unstuck_t) S.omega = 0;
    S.theta = fmod(S.theta + S.omega * dt, PI2);
    A.tau += tq;
}

static void sensing(double dt, uint64_t now_ns)
{
    // three dividers with their capacitors, joined by the 3 x 10k star
    const double nn = (S.vcmp[0] + S.vcmp[1] + S.vcmp[2]) / 3;
    const double c = P.c_bemf + 5e-12;
    for (int p = 0; p < 3; p++) {
        const double g = 1 / R_BEMF_TOP + 1 / R_BEMF_BOT + 1 / R_STAR;
        const double inf = (S.v[p] / R_BEMF_TOP + nn / R_STAR) / g;
        static double kf, kdt;
        if (dt != kdt) { kdt = dt; kf = 1 - exp(-dt * g / c); }
        S.vcmp[p] += (inf - S.vcmp[p]) * kf;
    }
    S.neutral = nn;
    // comparator: + star, - floating phase, no hysteresis as AM32 sets it
    const double noise = P.comp_noise * (2.0 * rand_r(&S.seed) / RAND_MAX - 1);
    const bool raw = nn + P.comp_offset + noise > S.vcmp[sitl_comp_phase];
    if (raw == (bool)sitl_comp_out) S.comp_t = 0; else S.comp_t += dt;
    if (S.comp_t > P.comp_delay) {
        S.comp_t = 0; sitl_comp_out = raw; A.comp_edges++;
        const uint32_t line = current_EXTI_LINE;
        if (raw ? (sitl_exti.RTSR & line) : (sitl_exti.FTSR & line)) {
            sitl_exti.PR |= line;
            if (sitl_exti.IMR & line) sitl_irq_pend(SITL_IRQ_COMP);
        }
    }
    // current: shunt, amplifier with its limits, 10k and 100 nF
    double vout = INA_GAIN * (R_SHUNT * S.ibus + P.ina_offset);
    vout = fmax(0.0, fmin(3.28, vout));
    S.vina += (vout - S.vina) * fmin(1, dt / P.ina_tau);
    S.isense += (S.vina - S.isense) * dt / (R_ISENSE * C_ISENSE);
    S.vsense += (S.vb * R_VBUS_BOT / (R_VBUS_TOP + R_VBUS_BOT) - S.vsense) * dt / (C_VBUS / (1 / R_VBUS_TOP + 1 / R_VBUS_BOT));
    static int k;
    if (++k >= 64) {
        k = 0;
        sitl_sensors_t s;
        s.bus_voltage = S.vsense * 11.0;                    // as the firmware constant expects
        s.bus_current = S.isense * 1000 / MILLIVOLT_PER_AMP;
        s.temperature_c = sitl_cfg.esc.temperature_c;
        s.rpm = S.omega * 60 / PI2;
        sitl_sensors_write(&s);
    }
    (void)now_ns;
}

static void logs(double t, double dt)
{
    // everything of the last 0.8 ms, written out when AM32 loses sync or a phase passes 150 A (ring) or inside a chosen window
    enum { RING = 8000 };
    static struct row { double t; float v[3], i[3], vb, ib, e[3], c[3], n, b[3], reg, th; uint8_t h, l, cp, co; } ring[RING];
    static unsigned at_, lost;
    struct row* q = &ring[at_++ % RING];
    *q = (struct row){ .t = t, .vb = S.vb, .ib = S.isw, .n = S.neutral, .reg = S.reg12, .th = S.theta, .cp = sitl_comp_phase, .co = sitl_comp_out };
    for (int p = 0; p < 3; p++) {
        q->v[p] = S.v[p]; q->i[p] = S.i[p]; q->e[p] = S.e[p]; q->c[p] = S.vcmp[p]; q->b[p] = S.boot[p];
        q->h |= S.cmd_h[p] << p; q->l |= S.cmd_l[p] << p;
    }
    unsigned first = at_ - 1, count = 0;
    if (t >= P.trace_t0 && t < P.trace_t1) count = 1;
    if (P.ring > 0 && t > P.ring && (desync_happened != lost || fabs(S.i[0]) > 150)) { first = at_ > RING ? at_ - RING : 0; count = at_ - first; P.ring = 0; }
    lost = desync_happened;
    for (unsigned k = first; f_trace && count; k++, count--) {
        const struct row* w = &ring[k % RING];
        fprintf(f_trace, "%.8f,%d,%d,%d,%d,%d,%d,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f,%.3f,%.2f,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f,%d,%d,%.3f,%.3f,%.3f,%.3f,%.5f\n",
            w->t, w->h & 1, w->h >> 1 & 1, w->h >> 2 & 1, w->l & 1, w->l >> 1 & 1, w->l >> 2 & 1, w->v[0], w->v[1], w->v[2],
            w->i[0], w->i[1], w->i[2], w->vb, w->ib, w->e[0], w->e[1], w->e[2], w->c[0], w->c[1], w->c[2], w->n,
            w->cp, w->co, w->b[0], w->b[1], w->b[2], w->reg, w->th);
    }
    static uint32_t desync; static int run = -1, arm = -1, stby = -1; static double rip;
    if (desync_happened != desync) { desync = desync_happened; event("AM32: lost sync, count %u, rpm %.0f", (unsigned)desync, S.omega * 60 / PI2); }
    if (running != run) { run = running; event("AM32: running %d", run); }
    if (armed != arm) { arm = armed; event("AM32: armed %d", arm); }
    if (S.standby != stby) { stby = S.standby; if (f_ev && t < 1e9) event("driver: standby %d", stby); }
    static int bto; if (bemf_timeout_happened != bto) { bto = bemf_timeout_happened; event("AM32: no back-EMF count %d", bto); }
    A.n++; A.vb += S.vb; A.vbmin = fmin(A.vbmin, S.vb); A.vbmax = fmax(A.vbmax, S.vb);
    A.ib += S.isw; A.ibmax = fmax(A.ibmax, S.isw);
    for (int p = 0; p < 3; p++) { A.irms[p] += S.i[p] * S.i[p]; A.ipk = fmax(A.ipk, fabs(S.i[p])); }
    const double r = S.ibatt - S.ibank; rip += r * r;
    A.t_all += dt;
    if (A.t_all >= P.agg) {
        if (f_stat) fprintf(f_stat, "%.4f,%.0f,%.3f,%.3f,%d,%u,%.3f,%.2f,%.2f,%.2f,%.1f,%.2f,%.2f,%.2f,%.1f,%.2f,%.2f,%.2f,%.1f,%d,%u,%d,%d,%d,%d,%d,%.2f\n",
            t, S.omega * 60 / PI2, throttle(t), duty_cycle / DUTY_FULL, running, (unsigned)desync_happened,
            A.vb / A.n, A.vbmin, A.vbmax, A.ib / A.n, A.ibmax, sqrt(A.irms[0] / A.n), sqrt(A.irms[1] / A.n), sqrt(A.irms[2] / A.n), A.ipk,
            A.bootmin, A.regmin, A.loss / A.t_all, S.isense * 1000, actual_current, battery_voltage,
            A.uv_boot, A.uv_reg, A.shoot, S.latched, S.standby, sqrt(rip / A.n));
        rip = 0; agg_reset();
    }
}

void motor_step(uint64_t now_ns, uint32_t dt_ns)
{
    const double dt = dt_ns * 1e-9, t = now_ns * 1e-9;
    static uint64_t next;
    if (now_ns >= next) { next = now_ns + 250000; send_dshot(t); }
    pins(now_ns, dt);
    driver(dt);
    // waiting for the arming second with everything off: take longer steps
    static uint32_t fine;
    if (!fine) fine = sitl_cfg.sim.physics_dt_ns;
    const bool idle = S.standby && t < 1.5 && S.omega == 0;
    sitl_cfg.sim.physics_dt_ns = idle ? 1000 : fine;
    if (idle) return;
    power(dt, t);
    sensing(dt, now_ns);
    logs(t, dt);
    if (t >= P.t_end || S.vb != S.vb) {
        event("end: rpm %.0f, trips %d, lost sync %u", S.omega * 60 / PI2, S.trips, (unsigned)desync_happened);
        if (f_stat) fclose(f_stat);
        if (f_trace) fclose(f_trace);
        _exit(0);
    }
}

// ---------------------------------------- rest of the simulator's interface
void motor_print_state(uint64_t now_ns, float ratio)
{
    fprintf(stderr, "t=%.1f x%.2f rpm=%.0f vb=%.2f duty=%u\n", now_ns * 1e-9, (double)ratio, S.omega * 60 / PI2, S.vb, duty_cycle);
}
void motor_get_state(double* theta, double* omega, double i[3])
{
    *theta = S.theta; *omega = S.omega; memcpy(i, S.i, sizeof S.i);
}
void motor_get_live_state(float* omega, float* theta, float* theta_e, float i[3], float v[3], float* vbus, float* ibus)
{
    *omega = S.omega; *theta = S.theta; *theta_e = fmod(S.theta * (sitl_cfg.motor.poles / 2), PI2);
    for (int p = 0; p < 3; p++) { i[p] = S.i[p]; v[p] = S.v[p]; }
    *vbus = S.vb; *ibus = S.isw;
}
void motor_add_signals(double acc[8])
{
    for (int p = 0; p < 3; p++) { acc[p] += S.i[p]; acc[p + 3] += S.v[p]; }
    acc[6] += S.vb; acc[7] += S.isw;
}
void motor_add_audio(double acc[2]) { (void)acc; }
void motor_get_scope(float bemf[3], float filtered[3], float* neutral, int8_t diodes[3])
{
    for (int p = 0; p < 3; p++) { bemf[p] = S.e[p]; filtered[p] = S.vcmp[p] * 11; diodes[p] = 0; }
    *neutral = S.neutral * 11;
}
void motor_log_event(int kind, uint32_t a, uint32_t b, uint32_t c) { (void)kind; (void)a; (void)b; (void)c; }
void motor_log_mainloop(void) { }
void motor_log_commutation(int step) { (void)step; }
