<div align="center">

<img src="docs/banner.svg?v=2" alt="Supraharmonics Analyzer - real-time grid emission analysis, 9 to 150 kHz" width="100%">

![FPGA](https://img.shields.io/badge/Xilinx_Zynq--7000-ff9f1c?style=for-the-badge)
![Board](https://img.shields.io/badge/Digilent_Eclypse_Z7-b45309?style=for-the-badge)
![C](https://img.shields.io/badge/C_+_NEON-78350f?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-92400e?style=for-the-badge&logo=python&logoColor=white)

</div>

---

<img src="docs/assets/h-overview.svg?v=2" alt="Overview" width="100%">

A real-time **supraharmonics analyzer** for the electrical grid. Supraharmonics are the emissions between 2 and 150 kHz that power electronics inject into the network. This project measures them on a **Digilent Eclypse Z7** (Zynq-7000, XC7Z020) with a **Zmod Scope** ADC, computing a short-time Fourier transform in the FPGA and a **CISPR 16-1-1 quasi-peak detector** on the ARM processor.

- Measures **9 to 150 kHz** (CISPR Band A) at **50 Hz resolution**, 2820 bins, on **2 channels**.
- For every frame it outputs **12 spectra**: maximum, mean and RMS, before and after the quasi-peak detector, per channel.
- Streams the results over TCP to a Python analyzer with correction curves and max-hold views.

<img src="docs/assets/h-how.svg?v=2" alt="How it works" width="100%">

<img src="docs/assets/architecture.svg?v=2" alt="Measurement chain from the ADC to the quasi-peak spectrum" width="100%">

The FPGA acquires and transforms the signal at 100 MHz and writes frames to DDR through AXI DMA. A C program on the ARM cores applies the quasi-peak detector with the CISPR time constants, using NEON vector instructions and a closed-form polynomial instead of a lookup table (absolute error of about 9e-9 against 2e-5 for a 2048-entry table). A PC application then displays and exports the spectra.

<img src="docs/assets/h-results.svg?v=2" alt="Results" width="100%">

<img src="docs/assets/results.svg?v=2" alt="Resource usage and timing on the Eclypse Z7" width="100%">

Figures come from the Vivado implementation report of 31 May 2026.

<img src="docs/assets/h-gallery.svg?v=1" alt="Hardware" width="100%">

<p align="center">
  <img src="docs/photos/board-top.jpg" alt="Eclypse Z7 with Zmod Scope and Zmod AWG, top view" width="49%">
  <img src="docs/photos/board-angle.jpg" alt="Eclypse Z7 with Zmod Scope and Zmod AWG, angled view" width="49%">
</p>

Digilent Eclypse Z7 with the Zmod Scope (ADC, 2 channels) and a Zmod AWG used as a signal source.

<img src="docs/assets/h-measurements.svg?v=1" alt="Measurements" width="100%">

<img src="docs/assets/meas-charger.jpg?v=1" alt="Quasi-peak spectra of a 120 W laptop charger, voltage and current" width="100%">

<img src="docs/assets/meas-predetector.jpg?v=1" alt="Pre-detector maximum versus mean" width="100%">

<img src="docs/assets/meas-calibration.jpg?v=1" alt="Calibration with impulse trains" width="100%">

<img src="docs/assets/meas-window.jpg?v=1" alt="CISPR window" width="100%">

These plots come from the validation campaign of the April 2026 conference paper, measured with an earlier build of the system. They follow IEC 61000-4-30:2025, Annex D, with CISPR 16-1-1 quasi-peak detection.

<img src="docs/assets/h-structure.svg?v=2" alt="Repository structure" width="100%">

```
hdl/
├── src/           Verilog modules (heterodyne mixer, window, markers, TLAST, ...)
├── tb/            Testbenches
├── constraints/   Pin and timing constraints
├── ip/            Standalone IP (DDS compiler, multiplier)
├── bd/            Block design exported as Tcl (heterodino.tcl)
├── data/          CISPR window coefficients (Q15)
└── heterodino_wrapper.xsa   Hardware description for Vitis / PetaLinux
software/
├── c/             DMA control, orchestrator and quasi-peak detector (ARM)
└── python/        Analyzer and viewer (PC)
legacy/            Earlier versions: first ADC capture design, Python and C prototypes
```

<img src="docs/assets/h-start.svg?v=2" alt="Getting started" width="100%">

**Hardware.** Create a Vivado project for the Eclypse Z7 (`xc7z020clg484-1`), add `hdl/src`, `hdl/ip` and `hdl/constraints`, then source `hdl/bd/heterodino.tcl` to recreate the block design. It needs the Digilent Zmod Scope controller IP (`ZmodScopeController` 1.2) in your IP repository.

**ARM side (PetaLinux).** Cross-compile the detector for the Zynq-7000:

```
arm-linux-gnueabihf-gcc -O3 -mcpu=cortex-a9 -mfpu=neon-vfpv3 -mfloat-abi=hard \
  -ffast-math -fno-math-errno -ftree-vectorize -funroll-loops -flto \
  software/c/dma_socket_sender_QP.c -o dsp_opt -lpthread -lm
```

**PC side.** Run the analyzer (needs Python with NumPy, Matplotlib and Tk):

```
python software/python/plot_cua_pico_arm.py
```

<img src="docs/assets/h-credits.svg?v=2" alt="Credits" width="100%">

Designed and implemented by **Yafhers Mendoza** together with **Roger Challco**.

**License:** to be defined. Until then, all rights reserved.

---

<div align="center">

Made by <a href="https://github.com/yafhers"><b>Yafhers Mendoza</b></a> · Electronic Engineer · FPGA · PCB Design · Embedded Systems

</div>
