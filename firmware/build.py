#!/usr/bin/env python3
"""Build AM32 for this board.

Fetches AM32 at a fixed commit into firmware/build/, adds this board as a target, compares the target's
pins with the schematic (pinmap.h), and compiles the normal and the CAN version.
Needs git, make, python3 and arm-none-eabi-gcc. Nothing of AM32 is stored in this repository.
The changes below are applied to AM32, so they are under its licence, GPL-3.0-or-later.
"""
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "build" / "AM32"
URL = "https://github.com/am32-firmware/AM32"
COMMIT = "c2e7fd70d5a10b6634eca35c711f03dc47a27c32"
NAMES = ("SISYPHUS_G431", "SISYPHUS_G431_CAN")

TARGET = """
#ifdef {name}
#define FIRMWARE_NAME "{short}"
#define FILE_NAME "{name}"
{can}#define DEAD_TIME 120                    // 750 ns: the high gate needs 0.40 to 0.56 us to switch off
#define HARDWARE_GROUP_G4_E
#define TARGET_STALL_PROTECTION_INTERVAL 12000
#define USE_SERIAL_TELEMETRY
#define VOLTAGE_ADC_PIN LL_GPIO_PIN_6
#define VOLTAGE_ADC_PORT GPIOA
#define VOLTAGE_ADC_CHANNEL LL_ADC_CHANNEL_3
#define CURRENT_ADC_PIN LL_GPIO_PIN_7
#define CURRENT_ADC_PORT GPIOA
#define CURRENT_ADC_CHANNEL LL_ADC_CHANNEL_4
#define NTC_ADC_PIN LL_GPIO_PIN_1
#define NTC_ADC_PORT GPIOB
#define NTC_ADC_CHANNEL LL_ADC_CHANNEL_12
#define USE_ADC_1_2
#define USE_NTC
#define HAVE_CONVERT_TEMPERATURE         // without it AM32 reads the processor's own sensor
#define MILLIVOLT_PER_AMP 20
#define CURRENT_OFFSET 0
#define TARGET_VOLTAGE_DIVIDER 110       // 100k over 10k
#define NO_POLLING_START
#define USE_HSE
#undef HSE_VALUE
#define HSE_VALUE 8000000
#define USE_HSE_BYPASS 1                 // an oscillator drives PF0, not a crystal
#endif
"""

# What AM32 expects on each processor pin with the target above, against the net it must be on.
PINS = {
    "PB4": "DSHOT", "PB6": "TLM", "PA6": "VBUS_SENSE", "PA7": "I_SENSE", "PB1": "TEMP",
    "PA10": "INH_A", "PB15": "INL_A", "PA9": "INH_B", "PB14": "INL_B", "PA8": "INH_C", "PB13": "INL_C",
    "PA5": "BEMF_A", "PA4": "BEMF_B", "PA0": "BEMF_C", "PA1": "NEUTRAL", "PA3": "NEUTRAL",
    "PF0": "HSE_8MHZ", "PA11": "CAN_RX", "PA12": "CAN_TX", "PA13": "SWDIO", "PA14": "SWCLK",
}


def sh(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{' '.join(cmd)} failed:\n{(r.stdout + r.stderr)[-3000:]}")
    return r.stdout


def check_pins():
    """The target's pins against pinmap.h, which comes from the schematic (motor 1)."""
    nets = {m[2].split("_")[0].split("-")[0]: m[1] for m in
            re.finditer(r'#define PIN_(\w+)_NAME "([^"]+)"', (HERE / "pinmap.h").read_text())}
    bad = [f"{pin}: AM32 uses it as {want}, the board has {nets.get(pin)}" for pin, want in PINS.items()
           if want not in (nets.get(pin) or "")]
    if bad:
        sys.exit("pin mismatch\n" + "\n".join(bad))
    print(f"{len(PINS)} pins agree with the schematic")


def ntc_table():
    """Degrees for ADC = 0, 64 .. 4096: 10k B3380 thermistor to ground, 10k to 3.3 V."""
    out = []
    for i in range(65):
        x = min(max(i * 64, 16), 4080) / 4096
        t = 1 / (1 / 298.15 + math.log(x / (1 - x)) / 3380) - 273.15
        out.append(round(min(max(t, -40), 200)))
    return out


def once(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        sys.exit(f"{path.name}: expected one place to change, found {s.count(old)}: {old[:60]}")
    path.write_text(s.replace(old, new))


def main():
    check_pins()
    if not (SRC / ".git").exists():
        SRC.parent.mkdir(exist_ok=True)
        sh("git", "clone", "-q", "--filter=blob:none", URL, str(SRC))
    sh("git", "checkout", "-q", "-f", COMMIT, cwd=SRC)
    shutil.rmtree(SRC / "obj", ignore_errors=True)

    blocks = TARGET.format(name=NAMES[0], short="SISYPHUS", can="")
    blocks += TARGET.format(name=NAMES[1], short="SISYPHUS_CN",
                            can='#define DRONECAN_SUPPORT 1\n#define DRONECAN_NODE_NAME "org.sisyphus.esc"\n')
    mark = "\n#ifdef EPROPELLED_6S_4in1_G431_CAN\n"
    once(SRC / "Inc/targets.h", mark, blocks + mark)
    t = ", ".join(map(str, ntc_table()))
    once(SRC / "Inc/ntc_tables.h", "#ifdef USE_NTC\n",
         f"#ifdef USE_NTC\n#if defined({NAMES[0]}) || defined({NAMES[1]})\nint NTC_table[65] = {{ {t} }};\n#endif\n")
    # Limit the current in the motor wires. AM32 limits the battery current, which is smaller by the duty cycle.
    once(SRC / "Src/main.c",
         "if (use_current_limit && running) {\n                use_current_limit_adjust -= (int16_t)(doPidCalculations(&currentPid, actual_current,\n",
         "if (use_current_limit && running) {\n                use_current_limit_adjust -= (int16_t)(doPidCalculations(&currentPid,\n"
         "                    actual_current * 2000 / (duty_cycle > 100 ? duty_cycle : 100),\n")

    # AM32 reads a bootloader block at a fixed low address; GCC 12 and later take that for a null pointer.
    major = int(sh("arm-none-eabi-gcc", "-dumpversion").split(".")[0])
    cc = "arm-none-eabi-gcc" + (" --param=min-pagesize=0" if major >= 12 else "")
    for n in NAMES:
        log = sh("make", n, "ARM_SDK_PREFIX=arm-none-eabi-", f"CC={cc}", cwd=SRC)
        for line in log.splitlines():
            if "FLASH" in line or "RAM" in line:
                print(n, " ".join(line.split()))
        hexes = list((SRC / "obj").glob(f"AM32_{n}_[0-9]*.hex"))
        shutil.copy(hexes[0], HERE / "build" / f"{n}.hex")


main()
