
################################################################
# This is a generated script based on design: heterodino
#
# Though there are limitations about the generated script,
# the main purpose of this utility is to make learning
# IP Integrator Tcl commands easier.
################################################################

namespace eval _tcl {
proc get_script_folder {} {
   set script_path [file normalize [info script]]
   set script_folder [file dirname $script_path]
   return $script_folder
}
}
variable script_folder
set script_folder [_tcl::get_script_folder]

################################################################
# Check if script is running in correct Vivado version.
################################################################
set scripts_vivado_version 2024.2
set current_vivado_version [version -short]

if { [string first $scripts_vivado_version $current_vivado_version] == -1 } {
   puts ""
   if { [string compare $scripts_vivado_version $current_vivado_version] > 0 } {
      catch {common::send_gid_msg -ssname BD::TCL -id 2042 -severity "ERROR" " This script was generated using Vivado <$scripts_vivado_version> and is being run in <$current_vivado_version> of Vivado. Sourcing the script failed since it was created with a future version of Vivado."}

   } else {
     catch {common::send_gid_msg -ssname BD::TCL -id 2041 -severity "ERROR" "This script was generated using Vivado <$scripts_vivado_version> and is being run in <$current_vivado_version> of Vivado. Please run the script in Vivado <$scripts_vivado_version> then open the design in Vivado <$current_vivado_version>. Upgrade the design by running \"Tools => Report => Report IP Status...\", then run write_bd_tcl to create an updated script."}

   }

   return 1
}

################################################################
# START
################################################################

# To test this script, run the following commands from Vivado Tcl console:
# source heterodino_script.tcl


# The design that will be created by this Tcl script contains the following 
# module references:
# stft_window_controller, axis_cropper, axis_window_2ch, tlast_generator_frames, axis_marker_insert

# Please add the sources of those modules before sourcing this Tcl script.

# If there is no project opened, this script will create a
# project, but make sure you do not have an existing project
# <./myproj/project_1.xpr> in the current working folder.

set list_projs [get_projects -quiet]
if { $list_projs eq "" } {
   create_project project_1 myproj -part xc7z020clg484-1
   set_property BOARD_PART digilentinc.com:eclypse-z7:part0:1.1 [current_project]
}


# CHANGE DESIGN NAME HERE
variable design_name
set design_name heterodino

# If you do not already have an existing IP Integrator design open,
# you can create a design using the following command:
#    create_bd_design $design_name

# Creating design if needed
set errMsg ""
set nRet 0

set cur_design [current_bd_design -quiet]
set list_cells [get_bd_cells -quiet]

if { ${design_name} eq "" } {
   # USE CASES:
   #    1) Design_name not set

   set errMsg "Please set the variable <design_name> to a non-empty value."
   set nRet 1

} elseif { ${cur_design} ne "" && ${list_cells} eq "" } {
   # USE CASES:
   #    2): Current design opened AND is empty AND names same.
   #    3): Current design opened AND is empty AND names diff; design_name NOT in project.
   #    4): Current design opened AND is empty AND names diff; design_name exists in project.

   if { $cur_design ne $design_name } {
      common::send_gid_msg -ssname BD::TCL -id 2001 -severity "INFO" "Changing value of <design_name> from <$design_name> to <$cur_design> since current design is empty."
      set design_name [get_property NAME $cur_design]
   }
   common::send_gid_msg -ssname BD::TCL -id 2002 -severity "INFO" "Constructing design in IPI design <$cur_design>..."

} elseif { ${cur_design} ne "" && $list_cells ne "" && $cur_design eq $design_name } {
   # USE CASES:
   #    5) Current design opened AND has components AND same names.

   set errMsg "Design <$design_name> already exists in your project, please set the variable <design_name> to another value."
   set nRet 1
} elseif { [get_files -quiet ${design_name}.bd] ne "" } {
   # USE CASES: 
   #    6) Current opened design, has components, but diff names, design_name exists in project.
   #    7) No opened design, design_name exists in project.

   set errMsg "Design <$design_name> already exists in your project, please set the variable <design_name> to another value."
   set nRet 2

} else {
   # USE CASES:
   #    8) No opened design, design_name not in project.
   #    9) Current opened design, has components, but diff names, design_name not in project.

   common::send_gid_msg -ssname BD::TCL -id 2003 -severity "INFO" "Currently there is no design <$design_name> in project, so creating one..."

   create_bd_design $design_name

   common::send_gid_msg -ssname BD::TCL -id 2004 -severity "INFO" "Making design <$design_name> as current_bd_design."
   current_bd_design $design_name

}

common::send_gid_msg -ssname BD::TCL -id 2005 -severity "INFO" "Currently the variable <design_name> is equal to \"$design_name\"."

if { $nRet != 0 } {
   catch {common::send_gid_msg -ssname BD::TCL -id 2006 -severity "ERROR" $errMsg}
   return $nRet
}

set bCheckIPsPassed 1
##################################################################
# CHECK IPs
##################################################################
set bCheckIPs 1
if { $bCheckIPs == 1 } {
   set list_check_ips "\ 
xilinx.com:ip:processing_system7:5.5\
xilinx.com:ip:axi_gpio:2.0\
xilinx.com:ip:smartconnect:1.0\
xilinx.com:ip:proc_sys_reset:5.0\
xilinx.com:ip:xlconstant:1.1\
xilinx.com:ip:fir_compiler:7.2\
xilinx.com:ip:axi_dma:7.1\
xilinx.com:ip:xlconcat:2.1\
xilinx.com:ip:xlslice:1.0\
xilinx.com:ip:blk_mem_gen:8.4\
xilinx.com:ip:xfft:9.1\
xilinx.com:ip:cordic:6.0\
xilinx.com:inline_hdl:ilvector_logic:1.0\
digilent.com:user:ZmodScopeController:1.2\
"

   set list_ips_missing ""
   common::send_gid_msg -ssname BD::TCL -id 2011 -severity "INFO" "Checking if the following IPs exist in the project's IP catalog: $list_check_ips ."

   foreach ip_vlnv $list_check_ips {
      set ip_obj [get_ipdefs -all $ip_vlnv]
      if { $ip_obj eq "" } {
         lappend list_ips_missing $ip_vlnv
      }
   }

   if { $list_ips_missing ne "" } {
      catch {common::send_gid_msg -ssname BD::TCL -id 2012 -severity "ERROR" "The following IPs are not found in the IP Catalog:\n  $list_ips_missing\n\nResolution: Please add the repository containing the IP(s) to the project." }
      set bCheckIPsPassed 0
   }

}

##################################################################
# CHECK Modules
##################################################################
set bCheckModules 1
if { $bCheckModules == 1 } {
   set list_check_mods "\ 
stft_window_controller\
axis_cropper\
axis_window_2ch\
tlast_generator_frames\
axis_marker_insert\
"

   set list_mods_missing ""
   common::send_gid_msg -ssname BD::TCL -id 2020 -severity "INFO" "Checking if the following modules exist in the project's sources: $list_check_mods ."

   foreach mod_vlnv $list_check_mods {
      if { [can_resolve_reference $mod_vlnv] == 0 } {
         lappend list_mods_missing $mod_vlnv
      }
   }

   if { $list_mods_missing ne "" } {
      catch {common::send_gid_msg -ssname BD::TCL -id 2021 -severity "ERROR" "The following module(s) are not found in the project: $list_mods_missing" }
      common::send_gid_msg -ssname BD::TCL -id 2022 -severity "INFO" "Please add source files for the missing module(s) above."
      set bCheckIPsPassed 0
   }
}

if { $bCheckIPsPassed != 1 } {
  common::send_gid_msg -ssname BD::TCL -id 2023 -severity "WARNING" "Will not continue with creation of design due to the error(s) above."
  return 3
}

##################################################################
# DESIGN PROCs
##################################################################



# Procedure to create entire design; Provide argument to make
# procedure reusable. If parentCell is "", will use root.
proc create_root_design { parentCell } {

  variable script_folder
  variable design_name

  if { $parentCell eq "" } {
     set parentCell [get_bd_cells /]
  }

  # Get object for parentCell
  set parentObj [get_bd_cells $parentCell]
  if { $parentObj == "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2090 -severity "ERROR" "Unable to find parent cell <$parentCell>!"}
     return
  }

  # Make sure parentObj is hier blk
  set parentType [get_property TYPE $parentObj]
  if { $parentType ne "hier" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2091 -severity "ERROR" "Parent <$parentObj> has TYPE = <$parentType>. Expected to be <hier>."}
     return
  }

  # Save current instance; Restore later
  set oldCurInst [current_bd_instance .]

  # Set parent object as current
  current_bd_instance $parentObj


  # Create interface ports
  set DDR [ create_bd_intf_port -mode Master -vlnv xilinx.com:interface:ddrx_rtl:1.0 DDR ]

  set FIXED_IO [ create_bd_intf_port -mode Master -vlnv xilinx.com:display_processing_system7:fixedio_rtl:1.0 FIXED_IO ]

  set btn_2bits [ create_bd_intf_port -mode Master -vlnv xilinx.com:interface:gpio_rtl:1.0 btn_2bits ]

  set rgbled_6bits [ create_bd_intf_port -mode Master -vlnv xilinx.com:interface:gpio_rtl:1.0 rgbled_6bits ]


  # Create ports
  set sZmodRelayComL_0 [ create_bd_port -dir O sZmodRelayComL_0 ]
  set sZmodRelayComH_0 [ create_bd_port -dir O sZmodRelayComH_0 ]
  set sZmodCh2GainL_0 [ create_bd_port -dir O sZmodCh2GainL_0 ]
  set sZmodCh2GainH_0 [ create_bd_port -dir O sZmodCh2GainH_0 ]
  set sZmodCh1GainL_0 [ create_bd_port -dir O sZmodCh1GainL_0 ]
  set sZmodCh1GainH_0 [ create_bd_port -dir O sZmodCh1GainH_0 ]
  set sZmodCh2CouplingL_0 [ create_bd_port -dir O sZmodCh2CouplingL_0 ]
  set sZmodCh2CouplingH_0 [ create_bd_port -dir O sZmodCh2CouplingH_0 ]
  set sZmodCh1CouplingL_0 [ create_bd_port -dir O sZmodCh1CouplingL_0 ]
  set sZmodCh1CouplingH_0 [ create_bd_port -dir O sZmodCh1CouplingH_0 ]
  set sZmodADC_Sclk_0 [ create_bd_port -dir O sZmodADC_Sclk_0 ]
  set sZmodADC_CS_0 [ create_bd_port -dir O sZmodADC_CS_0 ]
  set sZmodADC_SDIO_0 [ create_bd_port -dir IO sZmodADC_SDIO_0 ]
  set iZmodSync_0 [ create_bd_port -dir O iZmodSync_0 ]
  set ZmodAdcClkIn_n_0 [ create_bd_port -dir O ZmodAdcClkIn_n_0 ]
  set ZmodAdcClkIn_p_0 [ create_bd_port -dir O ZmodAdcClkIn_p_0 ]
  set dZmodADC_Data_0 [ create_bd_port -dir I -from 13 -to 0 dZmodADC_Data_0 ]
  set ZmodDcoClk_0 [ create_bd_port -dir I -type clk ZmodDcoClk_0 ]
  set m_axis_tvalid_0 [ create_bd_port -dir O m_axis_tvalid_0 ]
  set m_axis_tlast_0 [ create_bd_port -dir O m_axis_tlast_0 ]
  set s_axis_s2mm_tready_0 [ create_bd_port -dir O s_axis_s2mm_tready_0 ]
  set s_axis_tready_0 [ create_bd_port -dir O s_axis_tready_0 ]
  set m_axis_tlast_1 [ create_bd_port -dir O m_axis_tlast_1 ]
  set m_axis_tvalid_1 [ create_bd_port -dir O m_axis_tvalid_1 ]
  set m_tlast_0 [ create_bd_port -dir O m_tlast_0 ]
  set m_tvalid_0 [ create_bd_port -dir O m_tvalid_0 ]
  set s_axis_data_tready_0 [ create_bd_port -dir O s_axis_data_tready_0 ]
  set m_axis_data_tvalid_0 [ create_bd_port -dir O m_axis_data_tvalid_0 ]
  set Res_0 [ create_bd_port -dir O -from 0 -to 0 Res_0 ]
  set tvalid_out_0 [ create_bd_port -dir O tvalid_out_0 ]
  set gpio2_io_o_0 [ create_bd_port -dir O -from 0 -to 0 gpio2_io_o_0 ]

  # Create instance: processing_system7_0, and set properties
  set processing_system7_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7:5.5 processing_system7_0 ]
  set_property -dict [list \
    CONFIG.PCW_ACT_APU_PERIPHERAL_FREQMHZ {666.666687} \
    CONFIG.PCW_ACT_CAN_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_DCI_PERIPHERAL_FREQMHZ {10.158730} \
    CONFIG.PCW_ACT_ENET0_PERIPHERAL_FREQMHZ {125.000000} \
    CONFIG.PCW_ACT_ENET1_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_FPGA0_PERIPHERAL_FREQMHZ {100.000000} \
    CONFIG.PCW_ACT_FPGA1_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_FPGA2_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_FPGA3_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_PCAP_PERIPHERAL_FREQMHZ {200.000000} \
    CONFIG.PCW_ACT_QSPI_PERIPHERAL_FREQMHZ {200.000000} \
    CONFIG.PCW_ACT_SDIO_PERIPHERAL_FREQMHZ {50.000000} \
    CONFIG.PCW_ACT_SMC_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_SPI_PERIPHERAL_FREQMHZ {10.000000} \
    CONFIG.PCW_ACT_TPIU_PERIPHERAL_FREQMHZ {200.000000} \
    CONFIG.PCW_ACT_TTC0_CLK0_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC0_CLK1_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC0_CLK2_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC1_CLK0_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC1_CLK1_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC1_CLK2_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_ACT_TTC_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_ACT_UART_PERIPHERAL_FREQMHZ {100.000000} \
    CONFIG.PCW_ACT_USB0_PERIPHERAL_FREQMHZ {60} \
    CONFIG.PCW_ACT_USB1_PERIPHERAL_FREQMHZ {60} \
    CONFIG.PCW_ACT_WDT_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_APU_CLK_RATIO_ENABLE {6:2:1} \
    CONFIG.PCW_APU_PERIPHERAL_FREQMHZ {666.666666} \
    CONFIG.PCW_CAN0_PERIPHERAL_CLKSRC {External} \
    CONFIG.PCW_CAN0_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_CAN1_PERIPHERAL_CLKSRC {External} \
    CONFIG.PCW_CAN1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_CAN_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_CAN_PERIPHERAL_VALID {0} \
    CONFIG.PCW_CLK0_FREQ {100000000} \
    CONFIG.PCW_CLK1_FREQ {10000000} \
    CONFIG.PCW_CLK2_FREQ {10000000} \
    CONFIG.PCW_CLK3_FREQ {10000000} \
    CONFIG.PCW_CPU_CPU_6X4X_MAX_RANGE {667} \
    CONFIG.PCW_CPU_PERIPHERAL_CLKSRC {ARM PLL} \
    CONFIG.PCW_CRYSTAL_PERIPHERAL_FREQMHZ {33.333333} \
    CONFIG.PCW_DCI_PERIPHERAL_CLKSRC {DDR PLL} \
    CONFIG.PCW_DCI_PERIPHERAL_FREQMHZ {10.159} \
    CONFIG.PCW_DDR_PERIPHERAL_CLKSRC {DDR PLL} \
    CONFIG.PCW_DDR_RAM_HIGHADDR {0x3FFFFFFF} \
    CONFIG.PCW_ENET0_ENET0_IO {MIO 16 .. 27} \
    CONFIG.PCW_ENET0_GRP_MDIO_ENABLE {1} \
    CONFIG.PCW_ENET0_GRP_MDIO_IO {MIO 52 .. 53} \
    CONFIG.PCW_ENET0_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_ENET0_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_ENET0_PERIPHERAL_FREQMHZ {1000 Mbps} \
    CONFIG.PCW_ENET0_RESET_ENABLE {1} \
    CONFIG.PCW_ENET0_RESET_IO {MIO 9} \
    CONFIG.PCW_ENET1_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_ENET1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_ENET_RESET_ENABLE {1} \
    CONFIG.PCW_ENET_RESET_POLARITY {Active Low} \
    CONFIG.PCW_ENET_RESET_SELECT {Share reset pin} \
    CONFIG.PCW_EN_4K_TIMER {0} \
    CONFIG.PCW_EN_CAN0 {0} \
    CONFIG.PCW_EN_CAN1 {0} \
    CONFIG.PCW_EN_CLK0_PORT {1} \
    CONFIG.PCW_EN_CLK1_PORT {0} \
    CONFIG.PCW_EN_CLK2_PORT {0} \
    CONFIG.PCW_EN_CLK3_PORT {0} \
    CONFIG.PCW_EN_DDR {1} \
    CONFIG.PCW_EN_EMIO_CAN0 {0} \
    CONFIG.PCW_EN_EMIO_CAN1 {0} \
    CONFIG.PCW_EN_EMIO_CD_SDIO0 {0} \
    CONFIG.PCW_EN_EMIO_CD_SDIO1 {0} \
    CONFIG.PCW_EN_EMIO_ENET0 {0} \
    CONFIG.PCW_EN_EMIO_ENET1 {0} \
    CONFIG.PCW_EN_EMIO_GPIO {0} \
    CONFIG.PCW_EN_EMIO_I2C0 {0} \
    CONFIG.PCW_EN_EMIO_I2C1 {0} \
    CONFIG.PCW_EN_EMIO_MODEM_UART0 {0} \
    CONFIG.PCW_EN_EMIO_MODEM_UART1 {0} \
    CONFIG.PCW_EN_EMIO_PJTAG {0} \
    CONFIG.PCW_EN_EMIO_SDIO0 {0} \
    CONFIG.PCW_EN_EMIO_SDIO1 {0} \
    CONFIG.PCW_EN_EMIO_SPI0 {0} \
    CONFIG.PCW_EN_EMIO_SPI1 {0} \
    CONFIG.PCW_EN_EMIO_SRAM_INT {0} \
    CONFIG.PCW_EN_EMIO_TRACE {0} \
    CONFIG.PCW_EN_EMIO_TTC0 {0} \
    CONFIG.PCW_EN_EMIO_TTC1 {0} \
    CONFIG.PCW_EN_EMIO_UART0 {0} \
    CONFIG.PCW_EN_EMIO_UART1 {0} \
    CONFIG.PCW_EN_EMIO_WDT {0} \
    CONFIG.PCW_EN_EMIO_WP_SDIO0 {0} \
    CONFIG.PCW_EN_EMIO_WP_SDIO1 {0} \
    CONFIG.PCW_EN_ENET0 {1} \
    CONFIG.PCW_EN_ENET1 {0} \
    CONFIG.PCW_EN_GPIO {1} \
    CONFIG.PCW_EN_I2C0 {0} \
    CONFIG.PCW_EN_I2C1 {1} \
    CONFIG.PCW_EN_MODEM_UART0 {0} \
    CONFIG.PCW_EN_MODEM_UART1 {0} \
    CONFIG.PCW_EN_PJTAG {0} \
    CONFIG.PCW_EN_QSPI {1} \
    CONFIG.PCW_EN_SDIO0 {1} \
    CONFIG.PCW_EN_SDIO1 {0} \
    CONFIG.PCW_EN_SMC {0} \
    CONFIG.PCW_EN_SPI0 {0} \
    CONFIG.PCW_EN_SPI1 {0} \
    CONFIG.PCW_EN_TRACE {0} \
    CONFIG.PCW_EN_TTC0 {0} \
    CONFIG.PCW_EN_TTC1 {0} \
    CONFIG.PCW_EN_UART0 {1} \
    CONFIG.PCW_EN_UART1 {0} \
    CONFIG.PCW_EN_USB0 {1} \
    CONFIG.PCW_EN_USB1 {0} \
    CONFIG.PCW_EN_WDT {0} \
    CONFIG.PCW_FCLK0_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_FCLK1_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_FCLK2_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_FCLK3_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_FCLK_CLK0_BUF {TRUE} \
    CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ {100} \
    CONFIG.PCW_FPGA1_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_FPGA2_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_FPGA3_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_FPGA_FCLK0_ENABLE {1} \
    CONFIG.PCW_GPIO_EMIO_GPIO_ENABLE {0} \
    CONFIG.PCW_GPIO_MIO_GPIO_ENABLE {1} \
    CONFIG.PCW_GPIO_MIO_GPIO_IO {MIO} \
    CONFIG.PCW_GPIO_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_I2C0_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_I2C0_RESET_ENABLE {0} \
    CONFIG.PCW_I2C1_GRP_INT_ENABLE {0} \
    CONFIG.PCW_I2C1_I2C1_IO {MIO 12 .. 13} \
    CONFIG.PCW_I2C1_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_I2C_PERIPHERAL_FREQMHZ {111.111115} \
    CONFIG.PCW_I2C_RESET_ENABLE {1} \
    CONFIG.PCW_I2C_RESET_POLARITY {Active Low} \
    CONFIG.PCW_I2C_RESET_SELECT {Share reset pin} \
    CONFIG.PCW_IRQ_F2P_INTR {1} \
    CONFIG.PCW_IRQ_F2P_MODE {DIRECT} \
    CONFIG.PCW_MIO_0_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_0_PULLUP {enabled} \
    CONFIG.PCW_MIO_0_SLEW {slow} \
    CONFIG.PCW_MIO_10_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_10_PULLUP {disabled} \
    CONFIG.PCW_MIO_10_SLEW {slow} \
    CONFIG.PCW_MIO_11_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_11_PULLUP {disabled} \
    CONFIG.PCW_MIO_11_SLEW {slow} \
    CONFIG.PCW_MIO_12_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_12_PULLUP {enabled} \
    CONFIG.PCW_MIO_12_SLEW {slow} \
    CONFIG.PCW_MIO_13_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_13_PULLUP {enabled} \
    CONFIG.PCW_MIO_13_SLEW {slow} \
    CONFIG.PCW_MIO_14_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_14_PULLUP {enabled} \
    CONFIG.PCW_MIO_14_SLEW {slow} \
    CONFIG.PCW_MIO_15_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_15_PULLUP {enabled} \
    CONFIG.PCW_MIO_15_SLEW {slow} \
    CONFIG.PCW_MIO_16_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_16_PULLUP {enabled} \
    CONFIG.PCW_MIO_16_SLEW {fast} \
    CONFIG.PCW_MIO_17_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_17_PULLUP {enabled} \
    CONFIG.PCW_MIO_17_SLEW {fast} \
    CONFIG.PCW_MIO_18_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_18_PULLUP {enabled} \
    CONFIG.PCW_MIO_18_SLEW {fast} \
    CONFIG.PCW_MIO_19_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_19_PULLUP {enabled} \
    CONFIG.PCW_MIO_19_SLEW {fast} \
    CONFIG.PCW_MIO_1_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_1_PULLUP {enabled} \
    CONFIG.PCW_MIO_1_SLEW {slow} \
    CONFIG.PCW_MIO_20_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_20_PULLUP {enabled} \
    CONFIG.PCW_MIO_20_SLEW {fast} \
    CONFIG.PCW_MIO_21_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_21_PULLUP {enabled} \
    CONFIG.PCW_MIO_21_SLEW {fast} \
    CONFIG.PCW_MIO_22_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_22_PULLUP {enabled} \
    CONFIG.PCW_MIO_22_SLEW {fast} \
    CONFIG.PCW_MIO_23_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_23_PULLUP {enabled} \
    CONFIG.PCW_MIO_23_SLEW {fast} \
    CONFIG.PCW_MIO_24_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_24_PULLUP {enabled} \
    CONFIG.PCW_MIO_24_SLEW {fast} \
    CONFIG.PCW_MIO_25_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_25_PULLUP {enabled} \
    CONFIG.PCW_MIO_25_SLEW {fast} \
    CONFIG.PCW_MIO_26_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_26_PULLUP {enabled} \
    CONFIG.PCW_MIO_26_SLEW {fast} \
    CONFIG.PCW_MIO_27_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_27_PULLUP {enabled} \
    CONFIG.PCW_MIO_27_SLEW {fast} \
    CONFIG.PCW_MIO_28_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_28_PULLUP {enabled} \
    CONFIG.PCW_MIO_28_SLEW {fast} \
    CONFIG.PCW_MIO_29_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_29_PULLUP {enabled} \
    CONFIG.PCW_MIO_29_SLEW {fast} \
    CONFIG.PCW_MIO_2_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_2_SLEW {slow} \
    CONFIG.PCW_MIO_30_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_30_PULLUP {enabled} \
    CONFIG.PCW_MIO_30_SLEW {fast} \
    CONFIG.PCW_MIO_31_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_31_PULLUP {enabled} \
    CONFIG.PCW_MIO_31_SLEW {fast} \
    CONFIG.PCW_MIO_32_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_32_PULLUP {enabled} \
    CONFIG.PCW_MIO_32_SLEW {fast} \
    CONFIG.PCW_MIO_33_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_33_PULLUP {enabled} \
    CONFIG.PCW_MIO_33_SLEW {fast} \
    CONFIG.PCW_MIO_34_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_34_PULLUP {enabled} \
    CONFIG.PCW_MIO_34_SLEW {fast} \
    CONFIG.PCW_MIO_35_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_35_PULLUP {enabled} \
    CONFIG.PCW_MIO_35_SLEW {fast} \
    CONFIG.PCW_MIO_36_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_36_PULLUP {enabled} \
    CONFIG.PCW_MIO_36_SLEW {fast} \
    CONFIG.PCW_MIO_37_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_37_PULLUP {enabled} \
    CONFIG.PCW_MIO_37_SLEW {fast} \
    CONFIG.PCW_MIO_38_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_38_PULLUP {enabled} \
    CONFIG.PCW_MIO_38_SLEW {fast} \
    CONFIG.PCW_MIO_39_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_39_PULLUP {enabled} \
    CONFIG.PCW_MIO_39_SLEW {fast} \
    CONFIG.PCW_MIO_3_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_3_SLEW {slow} \
    CONFIG.PCW_MIO_40_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_40_PULLUP {enabled} \
    CONFIG.PCW_MIO_40_SLEW {slow} \
    CONFIG.PCW_MIO_41_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_41_PULLUP {enabled} \
    CONFIG.PCW_MIO_41_SLEW {slow} \
    CONFIG.PCW_MIO_42_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_42_PULLUP {enabled} \
    CONFIG.PCW_MIO_42_SLEW {slow} \
    CONFIG.PCW_MIO_43_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_43_PULLUP {enabled} \
    CONFIG.PCW_MIO_43_SLEW {slow} \
    CONFIG.PCW_MIO_44_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_44_PULLUP {enabled} \
    CONFIG.PCW_MIO_44_SLEW {slow} \
    CONFIG.PCW_MIO_45_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_45_PULLUP {enabled} \
    CONFIG.PCW_MIO_45_SLEW {slow} \
    CONFIG.PCW_MIO_46_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_46_PULLUP {enabled} \
    CONFIG.PCW_MIO_46_SLEW {slow} \
    CONFIG.PCW_MIO_47_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_47_PULLUP {enabled} \
    CONFIG.PCW_MIO_47_SLEW {slow} \
    CONFIG.PCW_MIO_48_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_48_PULLUP {enabled} \
    CONFIG.PCW_MIO_48_SLEW {slow} \
    CONFIG.PCW_MIO_49_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_49_PULLUP {enabled} \
    CONFIG.PCW_MIO_49_SLEW {slow} \
    CONFIG.PCW_MIO_4_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_4_SLEW {slow} \
    CONFIG.PCW_MIO_50_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_50_PULLUP {enabled} \
    CONFIG.PCW_MIO_50_SLEW {slow} \
    CONFIG.PCW_MIO_51_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_51_PULLUP {enabled} \
    CONFIG.PCW_MIO_51_SLEW {slow} \
    CONFIG.PCW_MIO_52_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_52_PULLUP {enabled} \
    CONFIG.PCW_MIO_52_SLEW {slow} \
    CONFIG.PCW_MIO_53_IOTYPE {LVCMOS 1.8V} \
    CONFIG.PCW_MIO_53_PULLUP {enabled} \
    CONFIG.PCW_MIO_53_SLEW {slow} \
    CONFIG.PCW_MIO_5_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_5_SLEW {slow} \
    CONFIG.PCW_MIO_6_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_6_SLEW {slow} \
    CONFIG.PCW_MIO_7_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_7_SLEW {slow} \
    CONFIG.PCW_MIO_8_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_8_SLEW {slow} \
    CONFIG.PCW_MIO_9_IOTYPE {LVCMOS 3.3V} \
    CONFIG.PCW_MIO_9_PULLUP {enabled} \
    CONFIG.PCW_MIO_9_SLEW {slow} \
    CONFIG.PCW_MIO_TREE_PERIPHERALS {GPIO#Quad SPI Flash#Quad SPI Flash#Quad SPI Flash#Quad SPI Flash#Quad SPI Flash#Quad SPI Flash#GPIO#Quad SPI Flash#ENET Reset#GPIO#GPIO#I2C 1#I2C 1#UART 0#UART 0#Enet\
0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#Enet 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#USB 0#SD 0#SD 0#SD 0#SD 0#SD 0#SD 0#USB Reset#SD 0#GPIO#GPIO#GPIO#GPIO#Enet\
0#Enet 0} \
    CONFIG.PCW_MIO_TREE_SIGNALS {gpio[0]#qspi0_ss_b#qspi0_io[0]#qspi0_io[1]#qspi0_io[2]#qspi0_io[3]/HOLD_B#qspi0_sclk#gpio[7]#qspi_fbclk#reset#gpio[10]#gpio[11]#scl#sda#rx#tx#tx_clk#txd[0]#txd[1]#txd[2]#txd[3]#tx_ctl#rx_clk#rxd[0]#rxd[1]#rxd[2]#rxd[3]#rx_ctl#data[4]#dir#stp#nxt#data[0]#data[1]#data[2]#data[3]#clk#data[5]#data[6]#data[7]#clk#cmd#data[0]#data[1]#data[2]#data[3]#reset#cd#gpio[48]#gpio[49]#gpio[50]#gpio[51]#mdc#mdio}\
\
    CONFIG.PCW_NAND_CYCLES_T_AR {1} \
    CONFIG.PCW_NAND_CYCLES_T_CLR {1} \
    CONFIG.PCW_NAND_CYCLES_T_RC {11} \
    CONFIG.PCW_NAND_CYCLES_T_REA {1} \
    CONFIG.PCW_NAND_CYCLES_T_RR {1} \
    CONFIG.PCW_NAND_CYCLES_T_WC {11} \
    CONFIG.PCW_NAND_CYCLES_T_WP {1} \
    CONFIG.PCW_NOR_CS0_T_CEOE {1} \
    CONFIG.PCW_NOR_CS0_T_PC {1} \
    CONFIG.PCW_NOR_CS0_T_RC {11} \
    CONFIG.PCW_NOR_CS0_T_TR {1} \
    CONFIG.PCW_NOR_CS0_T_WC {11} \
    CONFIG.PCW_NOR_CS0_T_WP {1} \
    CONFIG.PCW_NOR_CS0_WE_TIME {0} \
    CONFIG.PCW_NOR_CS1_T_CEOE {1} \
    CONFIG.PCW_NOR_CS1_T_PC {1} \
    CONFIG.PCW_NOR_CS1_T_RC {11} \
    CONFIG.PCW_NOR_CS1_T_TR {1} \
    CONFIG.PCW_NOR_CS1_T_WC {11} \
    CONFIG.PCW_NOR_CS1_T_WP {1} \
    CONFIG.PCW_NOR_CS1_WE_TIME {0} \
    CONFIG.PCW_NOR_SRAM_CS0_T_CEOE {1} \
    CONFIG.PCW_NOR_SRAM_CS0_T_PC {1} \
    CONFIG.PCW_NOR_SRAM_CS0_T_RC {11} \
    CONFIG.PCW_NOR_SRAM_CS0_T_TR {1} \
    CONFIG.PCW_NOR_SRAM_CS0_T_WC {11} \
    CONFIG.PCW_NOR_SRAM_CS0_T_WP {1} \
    CONFIG.PCW_NOR_SRAM_CS0_WE_TIME {0} \
    CONFIG.PCW_NOR_SRAM_CS1_T_CEOE {1} \
    CONFIG.PCW_NOR_SRAM_CS1_T_PC {1} \
    CONFIG.PCW_NOR_SRAM_CS1_T_RC {11} \
    CONFIG.PCW_NOR_SRAM_CS1_T_TR {1} \
    CONFIG.PCW_NOR_SRAM_CS1_T_WC {11} \
    CONFIG.PCW_NOR_SRAM_CS1_T_WP {1} \
    CONFIG.PCW_NOR_SRAM_CS1_WE_TIME {0} \
    CONFIG.PCW_OVERRIDE_BASIC_CLOCK {0} \
    CONFIG.PCW_PACKAGE_DDR_BOARD_DELAY0 {0.311} \
    CONFIG.PCW_PACKAGE_DDR_BOARD_DELAY1 {0.311} \
    CONFIG.PCW_PACKAGE_DDR_BOARD_DELAY2 {0.304} \
    CONFIG.PCW_PACKAGE_DDR_BOARD_DELAY3 {0.304} \
    CONFIG.PCW_PACKAGE_DDR_DQS_TO_CLK_DELAY_0 {0.202} \
    CONFIG.PCW_PACKAGE_DDR_DQS_TO_CLK_DELAY_1 {0.202} \
    CONFIG.PCW_PACKAGE_DDR_DQS_TO_CLK_DELAY_2 {0.029} \
    CONFIG.PCW_PACKAGE_DDR_DQS_TO_CLK_DELAY_3 {0.031} \
    CONFIG.PCW_PCAP_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_PCAP_PERIPHERAL_FREQMHZ {200} \
    CONFIG.PCW_PERIPHERAL_BOARD_PRESET {part0} \
    CONFIG.PCW_PJTAG_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_PLL_BYPASSMODE_ENABLE {0} \
    CONFIG.PCW_PRESET_BANK0_VOLTAGE {LVCMOS 3.3V} \
    CONFIG.PCW_PRESET_BANK1_VOLTAGE {LVCMOS 1.8V} \
    CONFIG.PCW_QSPI_GRP_FBCLK_ENABLE {1} \
    CONFIG.PCW_QSPI_GRP_FBCLK_IO {MIO 8} \
    CONFIG.PCW_QSPI_GRP_IO1_ENABLE {0} \
    CONFIG.PCW_QSPI_GRP_SINGLE_SS_ENABLE {1} \
    CONFIG.PCW_QSPI_GRP_SINGLE_SS_IO {MIO 1 .. 6} \
    CONFIG.PCW_QSPI_GRP_SS1_ENABLE {0} \
    CONFIG.PCW_QSPI_INTERNAL_HIGHADDRESS {0xFCFFFFFF} \
    CONFIG.PCW_QSPI_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_QSPI_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_QSPI_PERIPHERAL_FREQMHZ {200} \
    CONFIG.PCW_QSPI_QSPI_IO {MIO 1 .. 6} \
    CONFIG.PCW_SD0_GRP_CD_ENABLE {1} \
    CONFIG.PCW_SD0_GRP_CD_IO {MIO 47} \
    CONFIG.PCW_SD0_GRP_POW_ENABLE {0} \
    CONFIG.PCW_SD0_GRP_WP_ENABLE {0} \
    CONFIG.PCW_SD0_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_SD0_SD0_IO {MIO 40 .. 45} \
    CONFIG.PCW_SD1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_SDIO_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_SDIO_PERIPHERAL_FREQMHZ {50} \
    CONFIG.PCW_SDIO_PERIPHERAL_VALID {1} \
    CONFIG.PCW_SINGLE_QSPI_DATA_MODE {x4} \
    CONFIG.PCW_SMC_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_SMC_PERIPHERAL_VALID {0} \
    CONFIG.PCW_SPI0_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_SPI1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_SPI_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_SPI_PERIPHERAL_VALID {0} \
    CONFIG.PCW_S_AXI_HP0_DATA_WIDTH {64} \
    CONFIG.PCW_S_AXI_HP1_DATA_WIDTH {64} \
    CONFIG.PCW_S_AXI_HP2_DATA_WIDTH {64} \
    CONFIG.PCW_S_AXI_HP3_DATA_WIDTH {64} \
    CONFIG.PCW_TPIU_PERIPHERAL_CLKSRC {External} \
    CONFIG.PCW_TRACE_INTERNAL_WIDTH {2} \
    CONFIG.PCW_TRACE_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_TTC0_CLK0_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC0_CLK0_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC0_CLK1_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC0_CLK1_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC0_CLK2_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC0_CLK2_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC0_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_TTC1_CLK0_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC1_CLK0_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC1_CLK1_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC1_CLK1_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC1_CLK2_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_TTC1_CLK2_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_TTC1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_UART0_BAUD_RATE {115200} \
    CONFIG.PCW_UART0_GRP_FULL_ENABLE {0} \
    CONFIG.PCW_UART0_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_UART0_UART0_IO {MIO 14 .. 15} \
    CONFIG.PCW_UART1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_UART_PERIPHERAL_CLKSRC {IO PLL} \
    CONFIG.PCW_UART_PERIPHERAL_FREQMHZ {100} \
    CONFIG.PCW_UART_PERIPHERAL_VALID {1} \
    CONFIG.PCW_UIPARAM_ACT_DDR_FREQ_MHZ {533.333374} \
    CONFIG.PCW_UIPARAM_DDR_ADV_ENABLE {0} \
    CONFIG.PCW_UIPARAM_DDR_AL {0} \
    CONFIG.PCW_UIPARAM_DDR_BL {8} \
    CONFIG.PCW_UIPARAM_DDR_BOARD_DELAY0 {0.311} \
    CONFIG.PCW_UIPARAM_DDR_BOARD_DELAY1 {0.311} \
    CONFIG.PCW_UIPARAM_DDR_BOARD_DELAY2 {0.304} \
    CONFIG.PCW_UIPARAM_DDR_BOARD_DELAY3 {0.304} \
    CONFIG.PCW_UIPARAM_DDR_BUS_WIDTH {32 Bit} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_0_LENGTH_MM {63.2909} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_0_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_0_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_1_LENGTH_MM {63.2909} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_1_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_1_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_2_LENGTH_MM {49.1639} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_2_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_2_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_3_LENGTH_MM {49.1639} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_3_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_3_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_CLOCK_STOP_EN {0} \
    CONFIG.PCW_UIPARAM_DDR_DQS_0_LENGTH_MM {32.2611} \
    CONFIG.PCW_UIPARAM_DDR_DQS_0_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQS_0_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQS_1_LENGTH_MM {32.2666} \
    CONFIG.PCW_UIPARAM_DDR_DQS_1_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQS_1_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQS_2_LENGTH_MM {44.6376} \
    CONFIG.PCW_UIPARAM_DDR_DQS_2_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQS_2_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQS_3_LENGTH_MM {44.3743} \
    CONFIG.PCW_UIPARAM_DDR_DQS_3_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQS_3_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQS_TO_CLK_DELAY_0 {0.202} \
    CONFIG.PCW_UIPARAM_DDR_DQS_TO_CLK_DELAY_1 {0.202} \
    CONFIG.PCW_UIPARAM_DDR_DQS_TO_CLK_DELAY_2 {0.029} \
    CONFIG.PCW_UIPARAM_DDR_DQS_TO_CLK_DELAY_3 {0.031} \
    CONFIG.PCW_UIPARAM_DDR_DQ_0_LENGTH_MM {32.5236} \
    CONFIG.PCW_UIPARAM_DDR_DQ_0_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQ_0_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQ_1_LENGTH_MM {32.3526} \
    CONFIG.PCW_UIPARAM_DDR_DQ_1_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQ_1_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQ_2_LENGTH_MM {44.4929} \
    CONFIG.PCW_UIPARAM_DDR_DQ_2_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQ_2_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_DQ_3_LENGTH_MM {44.4683} \
    CONFIG.PCW_UIPARAM_DDR_DQ_3_PACKAGE_LENGTH {0} \
    CONFIG.PCW_UIPARAM_DDR_DQ_3_PROPOGATION_DELAY {165.1} \
    CONFIG.PCW_UIPARAM_DDR_ENABLE {1} \
    CONFIG.PCW_UIPARAM_DDR_FREQ_MHZ {533.333333} \
    CONFIG.PCW_UIPARAM_DDR_HIGH_TEMP {Normal (0-85)} \
    CONFIG.PCW_UIPARAM_DDR_MEMORY_TYPE {DDR 3 (Low Voltage)} \
    CONFIG.PCW_UIPARAM_DDR_PARTNO {MT41K256M16 RE-125} \
    CONFIG.PCW_UIPARAM_DDR_TRAIN_DATA_EYE {1} \
    CONFIG.PCW_UIPARAM_DDR_TRAIN_READ_GATE {1} \
    CONFIG.PCW_UIPARAM_DDR_TRAIN_WRITE_LEVEL {1} \
    CONFIG.PCW_UIPARAM_DDR_USE_INTERNAL_VREF {0} \
    CONFIG.PCW_USB0_PERIPHERAL_ENABLE {1} \
    CONFIG.PCW_USB0_RESET_ENABLE {1} \
    CONFIG.PCW_USB0_RESET_IO {MIO 46} \
    CONFIG.PCW_USB0_USB0_IO {MIO 28 .. 39} \
    CONFIG.PCW_USB1_PERIPHERAL_ENABLE {0} \
    CONFIG.PCW_USB_RESET_ENABLE {1} \
    CONFIG.PCW_USB_RESET_POLARITY {Active Low} \
    CONFIG.PCW_USB_RESET_SELECT {Share reset pin} \
    CONFIG.PCW_USE_AXI_NONSECURE {0} \
    CONFIG.PCW_USE_CROSS_TRIGGER {0} \
    CONFIG.PCW_USE_FABRIC_INTERRUPT {1} \
    CONFIG.PCW_USE_S_AXI_HP0 {1} \
    CONFIG.PCW_WDT_PERIPHERAL_CLKSRC {CPU_1X} \
    CONFIG.PCW_WDT_PERIPHERAL_DIVISOR0 {1} \
    CONFIG.PCW_WDT_PERIPHERAL_ENABLE {0} \
  ] $processing_system7_0


  # Create instance: axi_gpio_0, and set properties
  set axi_gpio_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_0 ]
  set_property -dict [list \
    CONFIG.GPIO2_BOARD_INTERFACE {rgbled_6bits} \
    CONFIG.GPIO_BOARD_INTERFACE {btn_2bits} \
    CONFIG.USE_BOARD_FLOW {true} \
  ] $axi_gpio_0


  # Create instance: axi_smc, and set properties
  set axi_smc [ create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect:1.0 axi_smc ]
  set_property -dict [list \
    CONFIG.NUM_MI {9} \
    CONFIG.NUM_SI {1} \
  ] $axi_smc


  # Create instance: rst_ps7_0_100M, and set properties
  set rst_ps7_0_100M [ create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset:5.0 rst_ps7_0_100M ]

  # Create instance: xlconstant_0, and set properties
  set xlconstant_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_0 ]
  set_property CONFIG.CONST_VAL {0} $xlconstant_0


  # Create instance: axi_gpio_1, and set properties
  set axi_gpio_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_1 ]
  set_property -dict [list \
    CONFIG.C_ALL_INPUTS {0} \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x00000001} \
    CONFIG.C_DOUT_DEFAULT_2 {0x00000001} \
    CONFIG.C_GPIO2_WIDTH {1} \
    CONFIG.C_GPIO_WIDTH {1} \
    CONFIG.C_INTERRUPT_PRESENT {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_1


  # Create instance: proc_sys_reset_0, and set properties
  set proc_sys_reset_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset:5.0 proc_sys_reset_0 ]

  # Create instance: xlconstant_1, and set properties
  set xlconstant_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_1 ]
  set_property -dict [list \
    CONFIG.CONST_VAL {0x0F064} \
    CONFIG.CONST_WIDTH {18} \
  ] $xlconstant_1


  # Create instance: xlconstant_2, and set properties
  set xlconstant_2 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_2 ]
  set_property -dict [list \
    CONFIG.CONST_VAL {0X00007} \
    CONFIG.CONST_WIDTH {18} \
  ] $xlconstant_2


  # Create instance: axi_gpio_2, and set properties
  set axi_gpio_2 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_2 ]
  set_property -dict [list \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x0000F02E} \
    CONFIG.C_DOUT_DEFAULT_2 {0x000000A4} \
    CONFIG.C_GPIO2_WIDTH {18} \
    CONFIG.C_GPIO_WIDTH {18} \
    CONFIG.C_INTERRUPT_PRESENT {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_2


  # Create instance: axi_gpio_3, and set properties
  set axi_gpio_3 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_3 ]
  set_property -dict [list \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x0000EEAE} \
    CONFIG.C_DOUT_DEFAULT_2 {0x000000CE} \
    CONFIG.C_GPIO2_WIDTH {18} \
    CONFIG.C_GPIO_WIDTH {18} \
    CONFIG.C_INTERRUPT_PRESENT {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_3


  # Create instance: fir_compiler_0, and set properties
  set fir_compiler_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:fir_compiler:7.2 fir_compiler_0 ]
  set_property -dict [list \
    CONFIG.Clock_Frequency {100.0} \
    CONFIG.CoefficientVector {-0.0000000000, -0.0000512417, -0.0001006148, -0.0001454387, -0.0001831275, -0.0002112915, -0.0002278489, -0.0002311457, -0.0002200788, -0.0001942156, -0.0001539005, -0.0001003363,\
-0.0000356283, 0.0000372209, 0.0001143767, 0.0001913048, 0.0002629716, 0.0003241121, 0.0003695527, 0.0003945754, 0.0003952995, 0.0003690557, 0.0003147213, 0.0002329853, 0.0001265155, -0.0000000000, -0.0001399539,\
-0.0002850745, -0.0004258311, -0.0005519785, -0.0006532140, -0.0007199095, -0.0007438729, -0.0007190843, -0.0006423491, -0.0005138117, -0.0003372782, -0.0001203037, 0.0001259819, 0.0003873244, 0.0006470624,\
0.0008870849, 0.0010889802, 0.0012353105, 0.0013109297, 0.0013042552, 0.0012083956, 0.0010220438, 0.0007500491, 0.0004036043, -0.0000000000, -0.0004380697, -0.0008836372, -0.0013069810, -0.0016774609,\
-0.0019655601, -0.0021450120, -0.0021948649, -0.0021013401, -0.0018593353, -0.0014734462, -0.0009583967, -0.0003388088, 0.0003517237, 0.0010722409, 0.0017766425, 0.0024164249, 0.0029437797, 0.0033148682,\
0.0034930630, 0.0034519355, 0.0031777710, 0.0026714095, 0.0019492444, 0.0010432541, -0.0000000000, -0.0011214120, -0.0022523425, -0.0033184665, -0.0042442630, -0.0049578943, -0.0053961828, -0.0055093684,\
-0.0052653249, -0.0046529286, -0.0036843062, -0.0023957484, -0.0008471421, 0.0008801377, 0.0026868423, 0.0044608426, 0.0060832775, 0.0074355531, 0.0084068163, 0.0089014794, 0.0088463444, 0.0081968765,\
0.0069422045, 0.0051084786, 0.0027602953, -0.0000000000, -0.0030352107, -0.0061783357, -0.0092395930, -0.0120151218, -0.0142969608, -0.0158838086, -0.0165920089, -0.0162661706, -0.0147888308, -0.0120886015,\
-0.0081463048, -0.0029986990, 0.0032604855, 0.0104823410, 0.0184673991, 0.0269729098, 0.0357224731, 0.0444175866, 0.0527505557, 0.0604181365, 0.0671352304, 0.0726479374, 0.0767453020, 0.0792691474, 0.0801214901,\
0.0792691474, 0.0767453020, 0.0726479374, 0.0671352304, 0.0604181365, 0.0527505557, 0.0444175866, 0.0357224731, 0.0269729098, 0.0184673991, 0.0104823410, 0.0032604855, -0.0029986990, -0.0081463048, -0.0120886015,\
-0.0147888308, -0.0162661706, -0.0165920089, -0.0158838086, -0.0142969608, -0.0120151218, -0.0092395930, -0.0061783357, -0.0030352107, -0.0000000000, 0.0027602953, 0.0051084786, 0.0069422045, 0.0081968765,\
0.0088463444, 0.0089014794, 0.0084068163, 0.0074355531, 0.0060832775, 0.0044608426, 0.0026868423, 0.0008801377, -0.0008471421, -0.0023957484, -0.0036843062, -0.0046529286, -0.0052653249, -0.0055093684,\
-0.0053961828, -0.0049578943, -0.0042442630, -0.0033184665, -0.0022523425, -0.0011214120, -0.0000000000, 0.0010432541, 0.0019492444, 0.0026714095, 0.0031777710, 0.0034519355, 0.0034930630, 0.0033148682,\
0.0029437797, 0.0024164249, 0.0017766425, 0.0010722409, 0.0003517237, -0.0003388088, -0.0009583967, -0.0014734462, -0.0018593353, -0.0021013401, -0.0021948649, -0.0021450120, -0.0019655601, -0.0016774609,\
-0.0013069810, -0.0008836372, -0.0004380697, -0.0000000000, 0.0004036043, 0.0007500491, 0.0010220438, 0.0012083956, 0.0013042552, 0.0013109297, 0.0012353105, 0.0010889802, 0.0008870849, 0.0006470624, 0.0003873244,\
0.0001259819, -0.0001203037, -0.0003372782, -0.0005138117, -0.0006423491, -0.0007190843, -0.0007438729, -0.0007199095, -0.0006532140, -0.0005519785, -0.0004258311, -0.0002850745, -0.0001399539, -0.0000000000,\
0.0001265155, 0.0002329853, 0.0003147213, 0.0003690557, 0.0003952995, 0.0003945754, 0.0003695527, 0.0003241121, 0.0002629716, 0.0001913048, 0.0001143767, 0.0000372209, -0.0000356283, -0.0001003363, -0.0001539005,\
-0.0001942156, -0.0002200788, -0.0002311457, -0.0002278489, -0.0002112915, -0.0001831275, -0.0001454387, -0.0001006148, -0.0000512417, -0.0000000000} \
    CONFIG.Coefficient_Fractional_Bits {18} \
    CONFIG.Coefficient_Sets {1} \
    CONFIG.Coefficient_Sign {Signed} \
    CONFIG.Coefficient_Structure {Inferred} \
    CONFIG.Coefficient_Width {16} \
    CONFIG.ColumnConfig {1} \
    CONFIG.Decimation_Rate {61} \
    CONFIG.Filter_Architecture {Systolic_Multiply_Accumulate} \
    CONFIG.Filter_Type {Decimation} \
    CONFIG.Interpolation_Rate {1} \
    CONFIG.Number_Channels {1} \
    CONFIG.Number_Paths {2} \
    CONFIG.Output_Rounding_Mode {Symmetric_Rounding_to_Zero} \
    CONFIG.Output_Width {16} \
    CONFIG.Quantization {Quantize_Only} \
    CONFIG.RateSpecification {Frequency_Specification} \
    CONFIG.Sample_Frequency {25} \
    CONFIG.Zero_Pack_Factor {1} \
  ] $fir_compiler_0


  # Create instance: axi_gpio_4, and set properties
  set axi_gpio_4 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_4 ]
  set_property -dict [list \
    CONFIG.C_ALL_INPUTS {0} \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x01EC0002} \
    CONFIG.C_DOUT_DEFAULT_2 {0x000009C4} \
    CONFIG.C_GPIO2_WIDTH {16} \
    CONFIG.C_INTERRUPT_PRESENT {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_4


  # Create instance: axi_dma_0, and set properties
  set axi_dma_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_dma:7.1 axi_dma_0 ]
  set_property -dict [list \
    CONFIG.c_include_mm2s {0} \
    CONFIG.c_include_sg {0} \
    CONFIG.c_sg_length_width {26} \
  ] $axi_dma_0


  # Create instance: smartconnect_0, and set properties
  set smartconnect_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect:1.0 smartconnect_0 ]
  set_property CONFIG.NUM_SI {1} $smartconnect_0


  # Create instance: axi_gpio_5, and set properties
  set axi_gpio_5 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_5 ]
  set_property -dict [list \
    CONFIG.C_ALL_INPUTS {0} \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x00000004} \
    CONFIG.C_DOUT_DEFAULT_2 {0x000001AE} \
    CONFIG.C_GPIO_WIDTH {3} \
    CONFIG.C_INTERRUPT_PRESENT {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_5


  # Create instance: xlconcat_3, and set properties
  set xlconcat_3 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconcat:2.1 xlconcat_3 ]
  set_property CONFIG.NUM_PORTS {6} $xlconcat_3


  # Create instance: axi_gpio_6, and set properties
  set axi_gpio_6 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_6 ]
  set_property -dict [list \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_DOUT_DEFAULT {0x00010E07} \
    CONFIG.C_DOUT_DEFAULT_2 {0x00000200} \
    CONFIG.C_GPIO2_WIDTH {16} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_6


  # Create instance: xlslice_2, and set properties
  set xlslice_2 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_2 ]
  set_property CONFIG.DIN_FROM {15} $xlslice_2


  # Create instance: xlslice_3, and set properties
  set xlslice_3 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_3 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {31} \
    CONFIG.DIN_TO {16} \
  ] $xlslice_3


  # Create instance: blk_mem_gen_0, and set properties
  set blk_mem_gen_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:blk_mem_gen:8.4 blk_mem_gen_0 ]
  set_property -dict [list \
    CONFIG.Load_Init_File {false} \
    CONFIG.Memory_Type {Simple_Dual_Port_RAM} \
    CONFIG.Write_Depth_A {8192} \
    CONFIG.Write_Width_A {32} \
    CONFIG.use_bram_block {Stand_Alone} \
  ] $blk_mem_gen_0


  # Create instance: axi_gpio_7, and set properties
  set axi_gpio_7 [ create_bd_cell -type ip -vlnv xilinx.com:ip:axi_gpio:2.0 axi_gpio_7 ]
  set_property -dict [list \
    CONFIG.C_ALL_OUTPUTS {1} \
    CONFIG.C_ALL_OUTPUTS_2 {1} \
    CONFIG.C_GPIO2_WIDTH {1} \
    CONFIG.C_GPIO_WIDTH {1} \
    CONFIG.C_IS_DUAL {1} \
  ] $axi_gpio_7


  # Create instance: xlslice_1, and set properties
  set xlslice_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_1 ]
  set_property CONFIG.DIN_FROM {15} $xlslice_1


  # Create instance: xlslice_6, and set properties
  set xlslice_6 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_6 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {31} \
    CONFIG.DIN_TO {16} \
  ] $xlslice_6


  # Create instance: stft_window_controll_0, and set properties
  set block_name stft_window_controller
  set block_cell_name stft_window_controll_0
  if { [catch {set stft_window_controll_0 [create_bd_cell -type module -reference $block_name $block_cell_name] } errmsg] } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2095 -severity "ERROR" "Unable to add referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   } elseif { $stft_window_controll_0 eq "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2096 -severity "ERROR" "Unable to referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   }
  
  # Create instance: xfft_0, and set properties
  set xfft_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xfft:9.1 xfft_0 ]
  set_property -dict [list \
    CONFIG.channels {2} \
    CONFIG.implementation_options {radix_2_burst_io} \
    CONFIG.number_of_stages_using_block_ram_for_data_and_phase_factors {0} \
    CONFIG.output_ordering {natural_order} \
    CONFIG.rounding_modes {truncation} \
    CONFIG.scaling_options {block_floating_point} \
    CONFIG.target_clock_frequency {100} \
    CONFIG.target_data_throughput {50} \
    CONFIG.transform_length {8192} \
  ] $xfft_0


  # Create instance: xlconstant_5, and set properties
  set xlconstant_5 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_5 ]
  set_property -dict [list \
    CONFIG.CONST_VAL {0b00000011} \
    CONFIG.CONST_WIDTH {8} \
  ] $xlconstant_5


  # Create instance: xlconstant_6, and set properties
  set xlconstant_6 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_6 ]

  # Create instance: axis_cropper_0, and set properties
  set block_name axis_cropper
  set block_cell_name axis_cropper_0
  if { [catch {set axis_cropper_0 [create_bd_cell -type module -reference $block_name $block_cell_name] } errmsg] } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2095 -severity "ERROR" "Unable to add referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   } elseif { $axis_cropper_0 eq "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2096 -severity "ERROR" "Unable to referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   }
  
  # Create instance: axis_window_2ch_0, and set properties
  set block_name axis_window_2ch
  set block_cell_name axis_window_2ch_0
  if { [catch {set axis_window_2ch_0 [create_bd_cell -type module -reference $block_name $block_cell_name] } errmsg] } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2095 -severity "ERROR" "Unable to add referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   } elseif { $axis_window_2ch_0 eq "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2096 -severity "ERROR" "Unable to referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   }
  
  # Create instance: xlslice_4, and set properties
  set xlslice_4 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_4 ]
  set_property CONFIG.DIN_FROM {15} $xlslice_4


  # Create instance: xlconcat_5, and set properties
  set xlconcat_5 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconcat:2.1 xlconcat_5 ]
  set_property -dict [list \
    CONFIG.IN0_WIDTH {16} \
    CONFIG.IN1_WIDTH {16} \
    CONFIG.IN2_WIDTH {16} \
    CONFIG.IN3_WIDTH {16} \
    CONFIG.NUM_PORTS {4} \
  ] $xlconcat_5


  # Create instance: xlconstant_7, and set properties
  set xlconstant_7 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_7 ]
  set_property -dict [list \
    CONFIG.CONST_VAL {0} \
    CONFIG.CONST_WIDTH {16} \
  ] $xlconstant_7


  # Create instance: blk_mem_gen_1, and set properties
  set blk_mem_gen_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:blk_mem_gen:8.4 blk_mem_gen_1 ]
  set_property -dict [list \
    CONFIG.Coe_File {d:/GitHub/Eclypse_Z7_PetaLinux_DMA_ADC/ProyectoSTFT_C/STFTCORDIC/ventana_cispr_q15.coe} \
    CONFIG.Load_Init_File {true} \
    CONFIG.Memory_Type {Single_Port_ROM} \
    CONFIG.Write_Width_A {16} \
    CONFIG.use_bram_block {Stand_Alone} \
  ] $blk_mem_gen_1


  # Create instance: fir_compiler_1, and set properties
  set fir_compiler_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:fir_compiler:7.2 fir_compiler_1 ]
  set_property -dict [list \
    CONFIG.Clock_Frequency {100} \
    CONFIG.CoefficientVector {0.0000366166, 0.0000308712, 0.0000249746, 0.0000189329, 0.0000127522, 0.0000064390, -0.0000000000, -0.0000065574, -0.0000132251, -0.0000199944, -0.0000268554, -0.0000337974,\
-0.0000408083, -0.0000478749, -0.0000549824, -0.0000621146, -0.0000692537, -0.0000763802, -0.0000834728, -0.0000905085, -0.0000974625, -0.0001043081, -0.0001110168, -0.0001175583, -0.0001239006, -0.0001300100,\
-0.0001358510, -0.0001413869, -0.0001465793, -0.0001513889, -0.0001557750, -0.0001596964, -0.0001631110, -0.0001659762, -0.0001682495, -0.0001698882, -0.0001708502, -0.0001710939, -0.0001705787, -0.0001692654,\
-0.0001671163, -0.0001640958, -0.0001601704, -0.0001553095, -0.0001494854, -0.0001426739, -0.0001348542, -0.0001260101, -0.0001161292, -0.0001052042, -0.0000932328, -0.0000802178, -0.0000661680, -0.0000510976,\
-0.0000350272, -0.0000179836, 0.0000000000, 0.0000188836, 0.0000386207, 0.0000591577, 0.0000804345, 0.0001023840, 0.0001249321, 0.0001479981, 0.0001714949, 0.0001953287, 0.0002193994, 0.0002436010, 0.0002678220,\
0.0002919452, 0.0003158487, 0.0003394059, 0.0003624862, 0.0003849555, 0.0004066767, 0.0004275101, 0.0004473146, 0.0004659476, 0.0004832665, 0.0004991286, 0.0005133926, 0.0005259190, 0.0005365709, 0.0005452148,\
0.0005517216, 0.0005559673, 0.0005578338, 0.0005572099, 0.0005539920, 0.0005480850, 0.0005394031, 0.0005278703, 0.0005134217, 0.0004960041, 0.0004755761, 0.0004521099, 0.0004255906, 0.0003960181, 0.0003634066,\
0.0003277856, 0.0002892001, 0.0002477114, 0.0002033965, 0.0001563493, 0.0001066800, 0.0000545157, -0.0000000000, -0.0000567070, -0.0001154287, -0.0001759724, -0.0002381299, -0.0003016773, -0.0003663761,\
-0.0004319738, -0.0004982041, -0.0005647883, -0.0006314357, -0.0006978448, -0.0007637045, -0.0008286946, -0.0008924878, -0.0009547503, -0.0010151435, -0.0010733253, -0.0011289515, -0.0011816775, -0.0012311596,\
-0.0012770566, -0.0013190319, -0.0013567545, -0.0013899012, -0.0014181580, -0.0014412221, -0.0014588034, -0.0014706261, -0.0014764307, -0.0014759756, -0.0014690385, -0.0014554184, -0.0014349367, -0.0014074390,\
-0.0013727967, -0.0013309078, -0.0012816989, -0.0012251257, -0.0011611748, -0.0010898642, -0.0010112445, -0.0009253994, -0.0008324469, -0.0007325393, -0.0006258639, -0.0005126434, -0.0003931356, -0.0002676342,\
-0.0001364677, 0.0000000000, 0.0001413706, 0.0002872116, 0.0004370575, 0.0005904101, 0.0007467399, 0.0009054872, 0.0010660636, 0.0012278529, 0.0013902134, 0.0015524793, 0.0017139626, 0.0018739551, 0.0020317307,\
0.0021865474, 0.0023376501, 0.0024842723, 0.0026256395, 0.0027609714, 0.0028894845, 0.0030103953, 0.0031229228, 0.0032262914, 0.0033197342, 0.0034024954, 0.0034738337, 0.0035330251, 0.0035793659, 0.0036121755,\
0.0036307994, 0.0036346121, 0.0036230201, 0.0035954640, 0.0035514219, 0.0034904114, 0.0034119925, 0.0033157695, 0.0032013936, 0.0030685650, 0.0029170343, 0.0027466052, 0.0025571352, 0.0023485378, 0.0021207833,\
0.0018739003, 0.0016079760, 0.0013231577, 0.0010196528, 0.0006977292, 0.0003577152, 0.0000000000, -0.0003749674, -0.0007666782, -0.0011745647, -0.0015980017, -0.0020363069, -0.0024887429, -0.0029545189,\
-0.0034327918, -0.0039226692, -0.0044232107, -0.0049334310, -0.0054523020, -0.0059787558, -0.0065116877, -0.0070499590, -0.0075924003, -0.0081378151, -0.0086849829, -0.0092326631, -0.0097795985, -0.0103245190,\
-0.0108661457, -0.0114031947, -0.0119343809, -0.0124584220, -0.0129740427, -0.0134799786, -0.0139749800, -0.0144578162, -0.0149272791, -0.0153821871, -0.0158213893, -0.0162437685, -0.0166482454, -0.0170337821,\
-0.0173993849, -0.0177441082, -0.0180670571, -0.0183673909, -0.0186443252, -0.0188971350, -0.0191251567, -0.0193277907, -0.0195045031, -0.0196548275, -0.0197783666, -0.0198747937, -0.0199438532, -0.0199853624,\
0.9799613383, -0.0199853624, -0.0199438532, -0.0198747937, -0.0197783666, -0.0196548275, -0.0195045031, -0.0193277907, -0.0191251567, -0.0188971350, -0.0186443252, -0.0183673909, -0.0180670571, -0.0177441082,\
-0.0173993849, -0.0170337821, -0.0166482454, -0.0162437685, -0.0158213893, -0.0153821871, -0.0149272791, -0.0144578162, -0.0139749800, -0.0134799786, -0.0129740427, -0.0124584220, -0.0119343809, -0.0114031947,\
-0.0108661457, -0.0103245190, -0.0097795985, -0.0092326631, -0.0086849829, -0.0081378151, -0.0075924003, -0.0070499590, -0.0065116877, -0.0059787558, -0.0054523020, -0.0049334310, -0.0044232107, -0.0039226692,\
-0.0034327918, -0.0029545189, -0.0024887429, -0.0020363069, -0.0015980017, -0.0011745647, -0.0007666782, -0.0003749674, 0.0000000000, 0.0003577152, 0.0006977292, 0.0010196528, 0.0013231577, 0.0016079760,\
0.0018739003, 0.0021207833, 0.0023485378, 0.0025571352, 0.0027466052, 0.0029170343, 0.0030685650, 0.0032013936, 0.0033157695, 0.0034119925, 0.0034904114, 0.0035514219, 0.0035954640, 0.0036230201, 0.0036346121,\
0.0036307994, 0.0036121755, 0.0035793659, 0.0035330251, 0.0034738337, 0.0034024954, 0.0033197342, 0.0032262914, 0.0031229228, 0.0030103953, 0.0028894845, 0.0027609714, 0.0026256395, 0.0024842723, 0.0023376501,\
0.0021865474, 0.0020317307, 0.0018739551, 0.0017139626, 0.0015524793, 0.0013902134, 0.0012278529, 0.0010660636, 0.0009054872, 0.0007467399, 0.0005904101, 0.0004370575, 0.0002872116, 0.0001413706, 0.0000000000,\
-0.0001364677, -0.0002676342, -0.0003931356, -0.0005126434, -0.0006258639, -0.0007325393, -0.0008324469, -0.0009253994, -0.0010112445, -0.0010898642, -0.0011611748, -0.0012251257, -0.0012816989, -0.0013309078,\
-0.0013727967, -0.0014074390, -0.0014349367, -0.0014554184, -0.0014690385, -0.0014759756, -0.0014764307, -0.0014706261, -0.0014588034, -0.0014412221, -0.0014181580, -0.0013899012, -0.0013567545, -0.0013190319,\
-0.0012770566, -0.0012311596, -0.0011816775, -0.0011289515, -0.0010733253, -0.0010151435, -0.0009547503, -0.0008924878, -0.0008286946, -0.0007637045, -0.0006978448, -0.0006314357, -0.0005647883, -0.0004982041,\
-0.0004319738, -0.0003663761, -0.0003016773, -0.0002381299, -0.0001759724, -0.0001154287, -0.0000567070, -0.0000000000, 0.0000545157, 0.0001066800, 0.0001563493, 0.0002033965, 0.0002477114, 0.0002892001,\
0.0003277856, 0.0003634066, 0.0003960181, 0.0004255906, 0.0004521099, 0.0004755761, 0.0004960041, 0.0005134217, 0.0005278703, 0.0005394031, 0.0005480850, 0.0005539920, 0.0005572099, 0.0005578338, 0.0005559673,\
0.0005517216, 0.0005452148, 0.0005365709, 0.0005259190, 0.0005133926, 0.0004991286, 0.0004832665, 0.0004659476, 0.0004473146, 0.0004275101, 0.0004066767, 0.0003849555, 0.0003624862, 0.0003394059, 0.0003158487,\
0.0002919452, 0.0002678220, 0.0002436010, 0.0002193994, 0.0001953287, 0.0001714949, 0.0001479981, 0.0001249321, 0.0001023840, 0.0000804345, 0.0000591577, 0.0000386207, 0.0000188836, 0.0000000000, -0.0000179836,\
-0.0000350272, -0.0000510976, -0.0000661680, -0.0000802178, -0.0000932328, -0.0001052042, -0.0001161292, -0.0001260101, -0.0001348542, -0.0001426739, -0.0001494854, -0.0001553095, -0.0001601704, -0.0001640958,\
-0.0001671163, -0.0001692654, -0.0001705787, -0.0001710939, -0.0001708502, -0.0001698882, -0.0001682495, -0.0001659762, -0.0001631110, -0.0001596964, -0.0001557750, -0.0001513889, -0.0001465793, -0.0001413869,\
-0.0001358510, -0.0001300100, -0.0001239006, -0.0001175583, -0.0001110168, -0.0001043081, -0.0000974625, -0.0000905085, -0.0000834728, -0.0000763802, -0.0000692537, -0.0000621146, -0.0000549824, -0.0000478749,\
-0.0000408083, -0.0000337974, -0.0000268554, -0.0000199944, -0.0000132251, -0.0000065574, -0.0000000000, 0.0000064390, 0.0000127522, 0.0000189329, 0.0000249746, 0.0000308712, 0.0000366166} \
    CONFIG.Coefficient_Fractional_Bits {15} \
    CONFIG.Coefficient_Sets {1} \
    CONFIG.Coefficient_Sign {Signed} \
    CONFIG.Coefficient_Structure {Inferred} \
    CONFIG.Coefficient_Width {16} \
    CONFIG.ColumnConfig {2} \
    CONFIG.Filter_Architecture {Systolic_Multiply_Accumulate} \
    CONFIG.Number_Paths {2} \
    CONFIG.Output_Rounding_Mode {Symmetric_Rounding_to_Zero} \
    CONFIG.Output_Width {16} \
    CONFIG.Quantization {Quantize_Only} \
    CONFIG.Sample_Frequency {0.409836065} \
  ] $fir_compiler_1


  # Create instance: tlast_generator_fram_0, and set properties
  set block_name tlast_generator_frames
  set block_cell_name tlast_generator_fram_0
  if { [catch {set tlast_generator_fram_0 [create_bd_cell -type module -reference $block_name $block_cell_name] } errmsg] } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2095 -severity "ERROR" "Unable to add referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   } elseif { $tlast_generator_fram_0 eq "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2096 -severity "ERROR" "Unable to referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   }
  
  # Create instance: xlslice_5, and set properties
  set xlslice_5 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_5 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {31} \
    CONFIG.DIN_TO {16} \
  ] $xlslice_5


  # Create instance: cordic_0, and set properties
  set cordic_0 [ create_bd_cell -type ip -vlnv xilinx.com:ip:cordic:6.0 cordic_0 ]
  set_property -dict [list \
    CONFIG.ARESETN {false} \
    CONFIG.Compensation_Scaling {No_Scale_Compensation} \
    CONFIG.Data_Format {SignedFraction} \
    CONFIG.Functional_Selection {Translate} \
    CONFIG.cartesian_has_tlast {true} \
    CONFIG.cartesian_has_tuser {false} \
    CONFIG.flow_control {Blocking} \
    CONFIG.out_tlast_behv {Pass_Cartesian_TLAST} \
    CONFIG.out_tready {true} \
  ] $cordic_0


  # Create instance: cordic_1, and set properties
  set cordic_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:cordic:6.0 cordic_1 ]
  set_property -dict [list \
    CONFIG.Compensation_Scaling {No_Scale_Compensation} \
    CONFIG.Data_Format {SignedFraction} \
    CONFIG.Functional_Selection {Translate} \
    CONFIG.cartesian_has_tlast {true} \
    CONFIG.flow_control {Blocking} \
    CONFIG.out_tlast_behv {Pass_Cartesian_TLAST} \
    CONFIG.out_tready {true} \
  ] $cordic_1


  # Create instance: ilvector_logic_0, and set properties
  set ilvector_logic_0 [ create_bd_cell -type inline_hdl -vlnv xilinx.com:inline_hdl:ilvector_logic:1.0 ilvector_logic_0 ]
  set_property CONFIG.C_SIZE {1} $ilvector_logic_0


  # Create instance: ilvector_logic_1, and set properties
  set ilvector_logic_1 [ create_bd_cell -type inline_hdl -vlnv xilinx.com:inline_hdl:ilvector_logic:1.0 ilvector_logic_1 ]
  set_property CONFIG.C_SIZE {1} $ilvector_logic_1


  # Create instance: xlslice_8, and set properties
  set xlslice_8 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_8 ]
  set_property CONFIG.DIN_FROM {15} $xlslice_8


  # Create instance: xlslice_9, and set properties
  set xlslice_9 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_9 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {15} \
    CONFIG.DIN_TO {0} \
  ] $xlslice_9


  # Create instance: xlconcat_1, and set properties
  set xlconcat_1 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconcat:2.1 xlconcat_1 ]
  set_property -dict [list \
    CONFIG.IN0_WIDTH {16} \
    CONFIG.IN1_WIDTH {16} \
  ] $xlconcat_1


  # Create instance: xlslice_10, and set properties
  set xlslice_10 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_10 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {31} \
    CONFIG.DIN_WIDTH {64} \
  ] $xlslice_10


  # Create instance: xlslice_11, and set properties
  set xlslice_11 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_11 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {63} \
    CONFIG.DIN_TO {32} \
    CONFIG.DIN_WIDTH {64} \
  ] $xlslice_11


  # Create instance: ilvector_logic_2, and set properties
  set ilvector_logic_2 [ create_bd_cell -type inline_hdl -vlnv xilinx.com:inline_hdl:ilvector_logic:1.0 ilvector_logic_2 ]
  set_property CONFIG.C_SIZE {1} $ilvector_logic_2


  # Create instance: xlslice_12, and set properties
  set xlslice_12 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_12 ]
  set_property -dict [list \
    CONFIG.DIN_FROM {0} \
    CONFIG.DIN_WIDTH {3} \
  ] $xlslice_12


  # Create instance: xlslice_13, and set properties
  set xlslice_13 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_13 ]
  set_property -dict [list \
    CONFIG.DIN_TO {1} \
    CONFIG.DIN_WIDTH {3} \
  ] $xlslice_13


  # Create instance: xlslice_14, and set properties
  set xlslice_14 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 xlslice_14 ]
  set_property -dict [list \
    CONFIG.DIN_TO {2} \
    CONFIG.DIN_WIDTH {3} \
  ] $xlslice_14


  # Create instance: axis_marker_insert_0, and set properties
  set block_name axis_marker_insert
  set block_cell_name axis_marker_insert_0
  if { [catch {set axis_marker_insert_0 [create_bd_cell -type module -reference $block_name $block_cell_name] } errmsg] } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2095 -severity "ERROR" "Unable to add referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   } elseif { $axis_marker_insert_0 eq "" } {
     catch {common::send_gid_msg -ssname BD::TCL -id 2096 -severity "ERROR" "Unable to referenced block <$block_name>. Please add the files for ${block_name}'s definition into the project."}
     return 1
   }
  
  # Create instance: xlconstant_3, and set properties
  set xlconstant_3 [ create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 xlconstant_3 ]
  set_property CONFIG.CONST_WIDTH {8} $xlconstant_3


  # Create instance: ZmodScopeController_0, and set properties
  set ZmodScopeController_0 [ create_bd_cell -type ip -vlnv digilent.com:user:ZmodScopeController:1.2 ZmodScopeController_0 ]
  set_property -dict [list \
    CONFIG.kCh1CouplingStatic {"1"} \
    CONFIG.kCh1GainStatic {"0"} \
    CONFIG.kCh2CouplingStatic {"1"} \
    CONFIG.kCh2GainStatic {"0"} \
    CONFIG.kExtCmdInterfaceEn {false} \
    CONFIG.kExtRelayConfigEn {true} \
    CONFIG.kExtSyncEn {false} \
  ] $ZmodScopeController_0


  # Create interface connections
  connect_bd_intf_net -intf_net axi_dma_0_M_AXI_S2MM [get_bd_intf_pins axi_dma_0/M_AXI_S2MM] [get_bd_intf_pins smartconnect_0/S00_AXI]
  connect_bd_intf_net -intf_net axi_gpio_0_GPIO [get_bd_intf_ports btn_2bits] [get_bd_intf_pins axi_gpio_0/GPIO]
  connect_bd_intf_net -intf_net axi_gpio_0_GPIO2 [get_bd_intf_ports rgbled_6bits] [get_bd_intf_pins axi_gpio_0/GPIO2]
  connect_bd_intf_net -intf_net axi_smc_M00_AXI [get_bd_intf_pins axi_smc/M00_AXI] [get_bd_intf_pins axi_gpio_0/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M01_AXI [get_bd_intf_pins axi_smc/M01_AXI] [get_bd_intf_pins axi_gpio_1/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M02_AXI [get_bd_intf_pins axi_smc/M02_AXI] [get_bd_intf_pins axi_gpio_2/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M03_AXI [get_bd_intf_pins axi_smc/M03_AXI] [get_bd_intf_pins axi_gpio_3/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M04_AXI [get_bd_intf_pins axi_smc/M04_AXI] [get_bd_intf_pins axi_gpio_4/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M05_AXI [get_bd_intf_pins axi_smc/M05_AXI] [get_bd_intf_pins axi_dma_0/S_AXI_LITE]
  connect_bd_intf_net -intf_net axi_smc_M06_AXI [get_bd_intf_pins axi_smc/M06_AXI] [get_bd_intf_pins axi_gpio_5/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M07_AXI [get_bd_intf_pins axi_smc/M07_AXI] [get_bd_intf_pins axi_gpio_6/S_AXI]
  connect_bd_intf_net -intf_net axi_smc_M08_AXI [get_bd_intf_pins axi_smc/M08_AXI] [get_bd_intf_pins axi_gpio_7/S_AXI]
  connect_bd_intf_net -intf_net axis_marker_insert_0_m_axis [get_bd_intf_pins axis_marker_insert_0/m_axis] [get_bd_intf_pins tlast_generator_fram_0/s_axis]
  connect_bd_intf_net -intf_net processing_system7_0_DDR [get_bd_intf_ports DDR] [get_bd_intf_pins processing_system7_0/DDR]
  connect_bd_intf_net -intf_net processing_system7_0_FIXED_IO [get_bd_intf_ports FIXED_IO] [get_bd_intf_pins processing_system7_0/FIXED_IO]
  connect_bd_intf_net -intf_net processing_system7_0_M_AXI_GP0 [get_bd_intf_pins processing_system7_0/M_AXI_GP0] [get_bd_intf_pins axi_smc/S00_AXI]
  connect_bd_intf_net -intf_net smartconnect_0_M00_AXI [get_bd_intf_pins smartconnect_0/M00_AXI] [get_bd_intf_pins processing_system7_0/S_AXI_HP0]
  connect_bd_intf_net -intf_net tlast_generator_fram_0_m_axis [get_bd_intf_pins tlast_generator_fram_0/m_axis] [get_bd_intf_pins axi_dma_0/S_AXIS_S2MM]

  # Create port connections
  connect_bd_net -net Net  [get_bd_ports sZmodADC_SDIO_0] \
  [get_bd_pins ZmodScopeController_0/sZmodADC_SDIO]
  connect_bd_net -net ZmodDcoClk_0_1  [get_bd_ports ZmodDcoClk_0] \
  [get_bd_pins ZmodScopeController_0/ZmodDcoClk]
  connect_bd_net -net ZmodScopeController_0_ZmodAdcClkIn_n  [get_bd_pins ZmodScopeController_0/ZmodAdcClkIn_n] \
  [get_bd_ports ZmodAdcClkIn_n_0]
  connect_bd_net -net ZmodScopeController_0_ZmodAdcClkIn_p  [get_bd_pins ZmodScopeController_0/ZmodAdcClkIn_p] \
  [get_bd_ports ZmodAdcClkIn_p_0]
  connect_bd_net -net ZmodScopeController_0_cDataAxisTdata  [get_bd_pins ZmodScopeController_0/cDataAxisTdata] \
  [get_bd_pins fir_compiler_0/s_axis_data_tdata]
  connect_bd_net -net ZmodScopeController_0_cDataAxisTvalid  [get_bd_pins ZmodScopeController_0/cDataAxisTvalid] \
  [get_bd_pins fir_compiler_0/s_axis_data_tvalid]
  connect_bd_net -net ZmodScopeController_0_iZmodSync  [get_bd_pins ZmodScopeController_0/iZmodSync] \
  [get_bd_ports iZmodSync_0]
  connect_bd_net -net ZmodScopeController_0_sZmodADC_CS  [get_bd_pins ZmodScopeController_0/sZmodADC_CS] \
  [get_bd_ports sZmodADC_CS_0]
  connect_bd_net -net ZmodScopeController_0_sZmodADC_Sclk  [get_bd_pins ZmodScopeController_0/sZmodADC_Sclk] \
  [get_bd_ports sZmodADC_Sclk_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh1CouplingH  [get_bd_pins ZmodScopeController_0/sZmodCh1CouplingH] \
  [get_bd_ports sZmodCh1CouplingH_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh1CouplingL  [get_bd_pins ZmodScopeController_0/sZmodCh1CouplingL] \
  [get_bd_ports sZmodCh1CouplingL_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh1GainH  [get_bd_pins ZmodScopeController_0/sZmodCh1GainH] \
  [get_bd_ports sZmodCh1GainH_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh1GainL  [get_bd_pins ZmodScopeController_0/sZmodCh1GainL] \
  [get_bd_ports sZmodCh1GainL_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh2CouplingH  [get_bd_pins ZmodScopeController_0/sZmodCh2CouplingH] \
  [get_bd_ports sZmodCh2CouplingH_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh2CouplingL  [get_bd_pins ZmodScopeController_0/sZmodCh2CouplingL] \
  [get_bd_ports sZmodCh2CouplingL_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh2GainH  [get_bd_pins ZmodScopeController_0/sZmodCh2GainH] \
  [get_bd_ports sZmodCh2GainH_0]
  connect_bd_net -net ZmodScopeController_0_sZmodCh2GainL  [get_bd_pins ZmodScopeController_0/sZmodCh2GainL] \
  [get_bd_ports sZmodCh2GainL_0]
  connect_bd_net -net ZmodScopeController_0_sZmodRelayComH  [get_bd_pins ZmodScopeController_0/sZmodRelayComH] \
  [get_bd_ports sZmodRelayComH_0]
  connect_bd_net -net ZmodScopeController_0_sZmodRelayComL  [get_bd_pins ZmodScopeController_0/sZmodRelayComL] \
  [get_bd_ports sZmodRelayComL_0]
  connect_bd_net -net axi_dma_0_s2mm_introut  [get_bd_pins axi_dma_0/s2mm_introut] \
  [get_bd_pins xlconcat_3/In0]
  connect_bd_net -net axi_dma_0_s_axis_s2mm_tready  [get_bd_pins axi_dma_0/s_axis_s2mm_tready] \
  [get_bd_ports s_axis_s2mm_tready_0] \
  [get_bd_pins tlast_generator_fram_0/m_axis_tready]
  connect_bd_net -net axi_gpio_1_gpio2_io_o  [get_bd_pins axi_gpio_1/gpio2_io_o] \
  [get_bd_pins proc_sys_reset_0/aux_reset_in]
  connect_bd_net -net axi_gpio_1_gpio_io_o  [get_bd_pins axi_gpio_1/gpio_io_o] \
  [get_bd_pins ZmodScopeController_0/sEnableAcquisition]
  connect_bd_net -net axi_gpio_1_ip2intc_irpt  [get_bd_pins axi_gpio_1/ip2intc_irpt] \
  [get_bd_pins xlconcat_3/In1]
  connect_bd_net -net axi_gpio_2_gpio2_io_o  [get_bd_pins axi_gpio_2/gpio2_io_o] \
  [get_bd_pins ZmodScopeController_0/cExtCh1LgAddCoef]
  connect_bd_net -net axi_gpio_2_gpio_io_o  [get_bd_pins axi_gpio_2/gpio_io_o] \
  [get_bd_pins ZmodScopeController_0/cExtCh1LgMultCoef]
  connect_bd_net -net axi_gpio_2_ip2intc_irpt  [get_bd_pins axi_gpio_2/ip2intc_irpt] \
  [get_bd_pins xlconcat_3/In2]
  connect_bd_net -net axi_gpio_3_gpio2_io_o  [get_bd_pins axi_gpio_3/gpio2_io_o] \
  [get_bd_pins ZmodScopeController_0/cExtCh2LgAddCoef]
  connect_bd_net -net axi_gpio_3_gpio_io_o  [get_bd_pins axi_gpio_3/gpio_io_o] \
  [get_bd_pins ZmodScopeController_0/cExtCh2LgMultCoef]
  connect_bd_net -net axi_gpio_3_ip2intc_irpt  [get_bd_pins axi_gpio_3/ip2intc_irpt] \
  [get_bd_pins xlconcat_3/In3]
  connect_bd_net -net axi_gpio_4_gpio2_io_o  [get_bd_pins axi_gpio_4/gpio2_io_o] \
  [get_bd_pins tlast_generator_fram_0/buffer_size]
  connect_bd_net -net axi_gpio_4_gpio_io_o  [get_bd_pins axi_gpio_4/gpio_io_o] \
  [get_bd_pins xlslice_1/Din] \
  [get_bd_pins xlslice_6/Din]
  connect_bd_net -net axi_gpio_4_ip2intc_irpt  [get_bd_pins axi_gpio_4/ip2intc_irpt] \
  [get_bd_pins xlconcat_3/In4]
  connect_bd_net -net axi_gpio_5_gpio_io_o  [get_bd_pins axi_gpio_5/gpio_io_o] \
  [get_bd_pins xlslice_12/Din] \
  [get_bd_pins xlslice_13/Din] \
  [get_bd_pins xlslice_14/Din]
  connect_bd_net -net axi_gpio_5_ip2intc_irpt  [get_bd_pins axi_gpio_5/ip2intc_irpt] \
  [get_bd_pins xlconcat_3/In5]
  connect_bd_net -net axi_gpio_6_gpio_io_o  [get_bd_pins axi_gpio_6/gpio_io_o] \
  [get_bd_pins xlslice_2/Din] \
  [get_bd_pins xlslice_3/Din]
  connect_bd_net -net axi_gpio_7_gpio2_io_o  [get_bd_pins axi_gpio_7/gpio2_io_o] \
  [get_bd_ports gpio2_io_o_0]
  connect_bd_net -net axi_gpio_7_gpio_io_o  [get_bd_pins axi_gpio_7/gpio_io_o] \
  [get_bd_pins stft_window_controll_0/enable]
  connect_bd_net -net axis_cropper_0_m_axis_tdata  [get_bd_pins axis_cropper_0/m_axis_tdata] \
  [get_bd_pins axis_marker_insert_0/s_axis_tdata]
  connect_bd_net -net axis_cropper_0_m_axis_tlast  [get_bd_pins axis_cropper_0/m_axis_tlast] \
  [get_bd_pins axis_marker_insert_0/s_axis_tlast]
  connect_bd_net -net axis_cropper_0_m_axis_tvalid  [get_bd_pins axis_cropper_0/m_axis_tvalid] \
  [get_bd_pins axis_marker_insert_0/s_axis_tvalid]
  connect_bd_net -net axis_cropper_0_s_axis_tready  [get_bd_pins axis_cropper_0/s_axis_tready] \
  [get_bd_pins cordic_0/m_axis_dout_tready] \
  [get_bd_pins cordic_1/m_axis_dout_tready]
  connect_bd_net -net axis_marker_insert_0_m_axis_tlast  [get_bd_pins axis_marker_insert_0/m_axis_tlast] \
  [get_bd_ports m_axis_tlast_1] \
  [get_bd_pins tlast_generator_fram_0/s_axis_tlast]
  connect_bd_net -net axis_marker_insert_0_m_axis_tvalid  [get_bd_pins axis_marker_insert_0/m_axis_tvalid] \
  [get_bd_ports m_axis_tvalid_1] \
  [get_bd_pins tlast_generator_fram_0/s_axis_tvalid]
  connect_bd_net -net axis_marker_insert_0_s_axis_tready  [get_bd_pins axis_marker_insert_0/s_axis_tready] \
  [get_bd_pins axis_cropper_0/m_axis_tready]
  connect_bd_net -net axis_window_2ch_0_addra  [get_bd_pins axis_window_2ch_0/addra] \
  [get_bd_pins blk_mem_gen_1/addra]
  connect_bd_net -net axis_window_2ch_0_ena  [get_bd_pins axis_window_2ch_0/ena] \
  [get_bd_pins blk_mem_gen_1/ena]
  connect_bd_net -net axis_window_2ch_0_m_tdata  [get_bd_pins axis_window_2ch_0/m_tdata] \
  [get_bd_pins xlslice_4/Din] \
  [get_bd_pins xlslice_5/Din]
  connect_bd_net -net axis_window_2ch_0_m_tlast  [get_bd_pins axis_window_2ch_0/m_tlast] \
  [get_bd_ports m_tlast_0] \
  [get_bd_pins xfft_0/s_axis_data_tlast]
  connect_bd_net -net axis_window_2ch_0_m_tvalid  [get_bd_pins axis_window_2ch_0/m_tvalid] \
  [get_bd_ports m_tvalid_0] \
  [get_bd_pins xfft_0/s_axis_data_tvalid]
  connect_bd_net -net blk_mem_gen_0_doutb  [get_bd_pins blk_mem_gen_0/doutb] \
  [get_bd_pins stft_window_controll_0/ram_dout]
  connect_bd_net -net blk_mem_gen_1_douta  [get_bd_pins blk_mem_gen_1/douta] \
  [get_bd_pins axis_window_2ch_0/douta]
  connect_bd_net -net cordic_0_m_axis_dout_tdata  [get_bd_pins cordic_0/m_axis_dout_tdata] \
  [get_bd_pins xlslice_8/Din]
  connect_bd_net -net cordic_0_m_axis_dout_tlast  [get_bd_pins cordic_0/m_axis_dout_tlast] \
  [get_bd_pins ilvector_logic_1/Op1]
  connect_bd_net -net cordic_0_m_axis_dout_tvalid  [get_bd_pins cordic_0/m_axis_dout_tvalid] \
  [get_bd_pins ilvector_logic_0/Op1]
  connect_bd_net -net cordic_0_s_axis_cartesian_tready  [get_bd_pins cordic_0/s_axis_cartesian_tready] \
  [get_bd_pins ilvector_logic_2/Op2]
  connect_bd_net -net cordic_1_m_axis_dout_tdata  [get_bd_pins cordic_1/m_axis_dout_tdata] \
  [get_bd_pins xlslice_9/Din]
  connect_bd_net -net cordic_1_m_axis_dout_tlast  [get_bd_pins cordic_1/m_axis_dout_tlast] \
  [get_bd_pins ilvector_logic_1/Op2]
  connect_bd_net -net cordic_1_m_axis_dout_tvalid  [get_bd_pins cordic_1/m_axis_dout_tvalid] \
  [get_bd_pins ilvector_logic_0/Op2]
  connect_bd_net -net cordic_1_s_axis_cartesian_tready  [get_bd_pins cordic_1/s_axis_cartesian_tready] \
  [get_bd_pins ilvector_logic_2/Op1]
  connect_bd_net -net dZmodADC_Data_0_1  [get_bd_ports dZmodADC_Data_0] \
  [get_bd_pins ZmodScopeController_0/dZmodADC_Data]
  connect_bd_net -net fir_compiler_0_m_axis_data_tdata  [get_bd_pins fir_compiler_0/m_axis_data_tdata] \
  [get_bd_pins fir_compiler_1/s_axis_data_tdata]
  connect_bd_net -net fir_compiler_0_m_axis_data_tvalid  [get_bd_pins fir_compiler_0/m_axis_data_tvalid] \
  [get_bd_pins fir_compiler_1/s_axis_data_tvalid]
  connect_bd_net -net fir_compiler_0_s_axis_data_tready  [get_bd_pins fir_compiler_0/s_axis_data_tready] \
  [get_bd_pins ZmodScopeController_0/cDataAxisTready]
  connect_bd_net -net fir_compiler_1_m_axis_data_tdata  [get_bd_pins fir_compiler_1/m_axis_data_tdata] \
  [get_bd_pins stft_window_controll_0/adc_tdata]
  connect_bd_net -net fir_compiler_1_m_axis_data_tvalid  [get_bd_pins fir_compiler_1/m_axis_data_tvalid] \
  [get_bd_ports m_axis_data_tvalid_0] \
  [get_bd_pins stft_window_controll_0/adc_tvalid]
  connect_bd_net -net ilvector_logic_0_Res  [get_bd_pins ilvector_logic_0/Res] \
  [get_bd_ports Res_0] \
  [get_bd_pins axis_cropper_0/s_axis_tvalid]
  connect_bd_net -net ilvector_logic_1_Res  [get_bd_pins ilvector_logic_1/Res] \
  [get_bd_pins axis_cropper_0/s_axis_tlast]
  connect_bd_net -net ilvector_logic_2_Res  [get_bd_pins ilvector_logic_2/Res] \
  [get_bd_pins xfft_0/m_axis_data_tready]
  connect_bd_net -net proc_sys_reset_0_peripheral_aresetn  [get_bd_pins proc_sys_reset_0/peripheral_aresetn] \
  [get_bd_pins axis_window_2ch_0/aresetn] \
  [get_bd_pins axis_cropper_0/aresetn] \
  [get_bd_pins tlast_generator_fram_0/aresetn] \
  [get_bd_pins stft_window_controll_0/aresetn] \
  [get_bd_pins axis_marker_insert_0/aresetn] \
  [get_bd_pins ZmodScopeController_0/aRst_n]
  connect_bd_net -net processing_system7_0_FCLK_CLK0  [get_bd_pins processing_system7_0/FCLK_CLK0] \
  [get_bd_pins fir_compiler_0/aclk] \
  [get_bd_pins axi_dma_0/m_axi_s2mm_aclk] \
  [get_bd_pins axi_dma_0/s_axi_lite_aclk] \
  [get_bd_pins blk_mem_gen_0/clka] \
  [get_bd_pins blk_mem_gen_0/clkb] \
  [get_bd_pins xfft_0/aclk] \
  [get_bd_pins axis_cropper_0/clk] \
  [get_bd_pins blk_mem_gen_1/clka] \
  [get_bd_pins axis_window_2ch_0/aclk] \
  [get_bd_pins fir_compiler_1/aclk] \
  [get_bd_pins tlast_generator_fram_0/clk] \
  [get_bd_pins stft_window_controll_0/clk] \
  [get_bd_pins cordic_1/aclk] \
  [get_bd_pins cordic_0/aclk] \
  [get_bd_pins axi_gpio_0/s_axi_aclk] \
  [get_bd_pins axi_gpio_1/s_axi_aclk] \
  [get_bd_pins axi_gpio_2/s_axi_aclk] \
  [get_bd_pins axi_gpio_3/s_axi_aclk] \
  [get_bd_pins axi_gpio_4/s_axi_aclk] \
  [get_bd_pins axi_gpio_5/s_axi_aclk] \
  [get_bd_pins axi_gpio_6/s_axi_aclk] \
  [get_bd_pins axi_gpio_7/s_axi_aclk] \
  [get_bd_pins axi_smc/aclk] \
  [get_bd_pins proc_sys_reset_0/slowest_sync_clk] \
  [get_bd_pins processing_system7_0/M_AXI_GP0_ACLK] \
  [get_bd_pins processing_system7_0/S_AXI_HP0_ACLK] \
  [get_bd_pins rst_ps7_0_100M/slowest_sync_clk] \
  [get_bd_pins smartconnect_0/aclk] \
  [get_bd_pins axis_marker_insert_0/clk] \
  [get_bd_pins ZmodScopeController_0/SysClk100] \
  [get_bd_pins ZmodScopeController_0/ADC_SamplingClk] \
  [get_bd_pins ZmodScopeController_0/ADC_InClk]
  connect_bd_net -net processing_system7_0_FCLK_RESET0_N  [get_bd_pins processing_system7_0/FCLK_RESET0_N] \
  [get_bd_pins proc_sys_reset_0/ext_reset_in] \
  [get_bd_pins rst_ps7_0_100M/ext_reset_in]
  connect_bd_net -net rst_ps7_0_100M_peripheral_aresetn  [get_bd_pins rst_ps7_0_100M/peripheral_aresetn] \
  [get_bd_pins axi_dma_0/axi_resetn] \
  [get_bd_pins axi_gpio_1/s_axi_aresetn] \
  [get_bd_pins axi_gpio_2/s_axi_aresetn] \
  [get_bd_pins axi_gpio_3/s_axi_aresetn] \
  [get_bd_pins axi_gpio_4/s_axi_aresetn] \
  [get_bd_pins axi_gpio_5/s_axi_aresetn] \
  [get_bd_pins axi_gpio_6/s_axi_aresetn] \
  [get_bd_pins axi_gpio_7/s_axi_aresetn] \
  [get_bd_pins axi_smc/aresetn] \
  [get_bd_pins smartconnect_0/aresetn] \
  [get_bd_pins axi_gpio_0/s_axi_aresetn]
  connect_bd_net -net stft_window_controll_0_ram_rd_addr  [get_bd_pins stft_window_controll_0/ram_rd_addr] \
  [get_bd_pins blk_mem_gen_0/addrb]
  connect_bd_net -net stft_window_controll_0_ram_rd_en  [get_bd_pins stft_window_controll_0/ram_rd_en] \
  [get_bd_pins blk_mem_gen_0/enb]
  connect_bd_net -net stft_window_controll_0_ram_wr_addr  [get_bd_pins stft_window_controll_0/ram_wr_addr] \
  [get_bd_pins blk_mem_gen_0/addra]
  connect_bd_net -net stft_window_controll_0_ram_wr_data  [get_bd_pins stft_window_controll_0/ram_wr_data] \
  [get_bd_pins blk_mem_gen_0/dina]
  connect_bd_net -net stft_window_controll_0_ram_wr_en  [get_bd_pins stft_window_controll_0/ram_wr_en] \
  [get_bd_pins blk_mem_gen_0/ena]
  connect_bd_net -net stft_window_controll_0_ram_wr_we  [get_bd_pins stft_window_controll_0/ram_wr_we] \
  [get_bd_pins blk_mem_gen_0/wea]
  connect_bd_net -net stft_window_controll_0_tdata_out  [get_bd_pins stft_window_controll_0/tdata_out] \
  [get_bd_pins axis_window_2ch_0/s_tdata]
  connect_bd_net -net stft_window_controll_0_tlast_out  [get_bd_pins stft_window_controll_0/tlast_out] \
  [get_bd_pins axis_window_2ch_0/s_tlast]
  connect_bd_net -net stft_window_controll_0_tvalid_out  [get_bd_pins stft_window_controll_0/tvalid_out] \
  [get_bd_ports tvalid_out_0] \
  [get_bd_pins axis_window_2ch_0/s_tvalid]
  connect_bd_net -net tlast_generator_fram_0_m_axis_tlast  [get_bd_pins tlast_generator_fram_0/m_axis_tlast] \
  [get_bd_ports m_axis_tlast_0] \
  [get_bd_pins axi_dma_0/s_axis_s2mm_tlast]
  connect_bd_net -net tlast_generator_fram_0_m_axis_tvalid  [get_bd_pins tlast_generator_fram_0/m_axis_tvalid] \
  [get_bd_ports m_axis_tvalid_0] \
  [get_bd_pins axi_dma_0/s_axis_s2mm_tvalid]
  connect_bd_net -net tlast_generator_fram_0_s_axis_tready  [get_bd_pins tlast_generator_fram_0/s_axis_tready] \
  [get_bd_ports s_axis_tready_0] \
  [get_bd_pins axis_marker_insert_0/m_axis_tready]
  connect_bd_net -net xfft_0_m_axis_data_tdata  [get_bd_pins xfft_0/m_axis_data_tdata] \
  [get_bd_pins xlslice_10/Din] \
  [get_bd_pins xlslice_11/Din]
  connect_bd_net -net xfft_0_m_axis_data_tlast  [get_bd_pins xfft_0/m_axis_data_tlast] \
  [get_bd_pins cordic_0/s_axis_cartesian_tlast] \
  [get_bd_pins cordic_1/s_axis_cartesian_tlast]
  connect_bd_net -net xfft_0_m_axis_data_tuser  [get_bd_pins xfft_0/m_axis_data_tuser] \
  [get_bd_pins axis_marker_insert_0/s_axis_tuser]
  connect_bd_net -net xfft_0_m_axis_data_tvalid  [get_bd_pins xfft_0/m_axis_data_tvalid] \
  [get_bd_pins cordic_0/s_axis_cartesian_tvalid] \
  [get_bd_pins cordic_1/s_axis_cartesian_tvalid]
  connect_bd_net -net xfft_0_s_axis_data_tready  [get_bd_pins xfft_0/s_axis_data_tready] \
  [get_bd_ports s_axis_data_tready_0] \
  [get_bd_pins axis_window_2ch_0/m_tready]
  connect_bd_net -net xlconcat_1_dout  [get_bd_pins xlconcat_1/dout] \
  [get_bd_pins axis_cropper_0/s_axis_tdata]
  connect_bd_net -net xlconcat_3_dout  [get_bd_pins xlconcat_3/dout] \
  [get_bd_pins processing_system7_0/IRQ_F2P]
  connect_bd_net -net xlconcat_5_dout  [get_bd_pins xlconcat_5/dout] \
  [get_bd_pins xfft_0/s_axis_data_tdata]
  connect_bd_net -net xlconstant_0_dout  [get_bd_pins xlconstant_0/dout] \
  [get_bd_pins ZmodScopeController_0/sTestMode]
  connect_bd_net -net xlconstant_1_dout  [get_bd_pins xlconstant_1/dout] \
  [get_bd_pins ZmodScopeController_0/cExtCh1HgMultCoef] \
  [get_bd_pins ZmodScopeController_0/cExtCh2HgMultCoef]
  connect_bd_net -net xlconstant_2_dout  [get_bd_pins xlconstant_2/dout] \
  [get_bd_pins ZmodScopeController_0/cExtCh1HgAddCoef] \
  [get_bd_pins ZmodScopeController_0/cExtCh2HgAddCoef]
  connect_bd_net -net xlconstant_3_dout  [get_bd_pins xlconstant_3/dout] \
  [get_bd_pins axis_marker_insert_0/blk_per_packet]
  connect_bd_net -net xlconstant_5_dout  [get_bd_pins xlconstant_5/dout] \
  [get_bd_pins xfft_0/s_axis_config_tdata]
  connect_bd_net -net xlconstant_6_dout  [get_bd_pins xlconstant_6/dout] \
  [get_bd_pins xfft_0/s_axis_config_tvalid]
  connect_bd_net -net xlconstant_7_dout  [get_bd_pins xlconstant_7/dout] \
  [get_bd_pins xlconcat_5/In1] \
  [get_bd_pins xlconcat_5/In3]
  connect_bd_net -net xlslice_10_Dout  [get_bd_pins xlslice_10/Dout] \
  [get_bd_pins cordic_0/s_axis_cartesian_tdata]
  connect_bd_net -net xlslice_11_Dout  [get_bd_pins xlslice_11/Dout] \
  [get_bd_pins cordic_1/s_axis_cartesian_tdata]
  connect_bd_net -net xlslice_12_Dout  [get_bd_pins xlslice_12/Dout] \
  [get_bd_pins ZmodScopeController_0/sCh1GainConfig]
  connect_bd_net -net xlslice_13_Dout  [get_bd_pins xlslice_13/Dout] \
  [get_bd_pins ZmodScopeController_0/sCh2GainConfig]
  connect_bd_net -net xlslice_14_Dout  [get_bd_pins xlslice_14/Dout] \
  [get_bd_pins ZmodScopeController_0/sCh1CouplingConfig] \
  [get_bd_pins ZmodScopeController_0/sCh2CouplingConfig]
  connect_bd_net -net xlslice_2_Dout  [get_bd_pins xlslice_2/Dout] \
  [get_bd_pins axis_cropper_0/crop_len]
  connect_bd_net -net xlslice_4_Dout  [get_bd_pins xlslice_4/Dout] \
  [get_bd_pins xlconcat_5/In0]
  connect_bd_net -net xlslice_5_Dout  [get_bd_pins xlslice_5/Dout] \
  [get_bd_pins xlconcat_5/In2]
  connect_bd_net -net xlslice_6_Dout  [get_bd_pins xlslice_6/Dout] \
  [get_bd_pins stft_window_controll_0/size_delay]
  connect_bd_net -net xlslice_8_Dout  [get_bd_pins xlslice_8/Dout] \
  [get_bd_pins xlconcat_1/In1]
  connect_bd_net -net xlslice_9_Dout  [get_bd_pins xlslice_9/Dout] \
  [get_bd_pins xlconcat_1/In0]

  # Create address segments
  assign_bd_address -offset 0x40400000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_dma_0/S_AXI_LITE/Reg] -force
  assign_bd_address -offset 0x41200000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_0/S_AXI/Reg] -force
  assign_bd_address -offset 0x41210000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_1/S_AXI/Reg] -force
  assign_bd_address -offset 0x41220000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_2/S_AXI/Reg] -force
  assign_bd_address -offset 0x41230000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_3/S_AXI/Reg] -force
  assign_bd_address -offset 0x41240000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_4/S_AXI/Reg] -force
  assign_bd_address -offset 0x41250000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_5/S_AXI/Reg] -force
  assign_bd_address -offset 0x41260000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_6/S_AXI/Reg] -force
  assign_bd_address -offset 0x41270000 -range 0x00010000 -target_address_space [get_bd_addr_spaces processing_system7_0/Data] [get_bd_addr_segs axi_gpio_7/S_AXI/Reg] -force
  assign_bd_address -offset 0x00000000 -range 0x40000000 -target_address_space [get_bd_addr_spaces axi_dma_0/Data_S2MM] [get_bd_addr_segs processing_system7_0/S_AXI_HP0/HP0_DDR_LOWOCM] -force


  # Restore current instance
  current_bd_instance $oldCurInst

  validate_bd_design
  save_bd_design
}
# End of create_root_design()


##################################################################
# MAIN FLOW
##################################################################

create_root_design ""


