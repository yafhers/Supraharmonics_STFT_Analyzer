#Zmod ADC Puerto A

#Relays
set_property PACKAGE_PIN T16 [get_ports sZmodCh1CouplingH_0];   #IO_L21P_T3_DQS Sch=syzygy_a_d_p[0]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh1CouplingH_0];  
set_property PACKAGE_PIN T17 [get_ports sZmodCh1CouplingL_0];   #IO_L21N_T3_DQS Sch=syzygy_a_d_n[0]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh1CouplingL_0];  
set_property PACKAGE_PIN R19 [get_ports sZmodCh2CouplingH_0];   #IO_L22P_T3 Sch=syzygy_a_d_p[1]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh2CouplingH_0];  
set_property PACKAGE_PIN T19 [get_ports sZmodCh2CouplingL_0];   #IO_L22N_T3 Sch=syzygy_a_d_n[1]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh2CouplingL_0];  
set_property PACKAGE_PIN N15 [get_ports sZmodCh1GainH_0];       #IO_L19P_T3 Sch=syzygy_a_d_p[5]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh1GainH_0];  
set_property PACKAGE_PIN P15 [get_ports sZmodCh1GainL_0];      #IO_L19N_T3_VREF Sch=syzygy_a_d_n[5]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh1GainL_0];  
set_property PACKAGE_PIN P17 [get_ports sZmodCh2GainH_0];     #IO_L20P_T3 Sch=syzygy_a_d_p[3]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh2GainH_0];  
set_property PACKAGE_PIN P18 [get_ports sZmodCh2GainL_0];    #IO_L20N_T3 Sch=syzygy_a_d_n[3]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodCh2GainL_0];  
set_property PACKAGE_PIN J20 [get_ports sZmodRelayComH_0];   #IO_L9P_T1_DQS Sch=syzygy_a_d_p[7]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodRelayComH_0];  
set_property PACKAGE_PIN K21 [get_ports sZmodRelayComL_0];   #IO_L9N_T1_DQS Sch=syzygy_a_d_n[7]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodRelayComL_0];  
# ADC
set_property PACKAGE_PIN R18 [get_ports sZmodADC_SDIO_0];   #IO_L23P_T3 Sch=syzygy_a_d_p[2]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodADC_SDIO_0];  
set_property DRIVE 4 [get_ports sZmodADC_SDIO_0];  
set_property PACKAGE_PIN M21 [get_ports sZmodADC_CS_0];    #IO_L15P_T2_DQS Sch=syzygy_a_s[26]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodADC_CS_0];  
set_property DRIVE 4 [get_ports sZmodADC_CS_0];  
set_property PACKAGE_PIN T18 [get_ports sZmodADC_Sclk_0];   #IO_L23N_T3 Sch=syzygy_a_d_n[2]  
set_property IOSTANDARD LVCMOS18 [get_ports sZmodADC_Sclk_0];  
set_property DRIVE 4 [get_ports sZmodADC_Sclk_0];  
set_property PACKAGE_PIN M22 [get_ports iZmodSync_0];      #IO_L15N_T2_DQS Sch=syzygy_a_s[27]  
set_property IOSTANDARD LVCMOS18 [get_ports iZmodSync_0];  
set_property DRIVE 4 [get_ports iZmodSync_0];  
set_property SLEW SLOW [get_ports iZmodSync_0];  
set_property PACKAGE_PIN M19 [get_ports ZmodDcoClk_0];    #IO_L13P_T2_MRCC Sch=syzygy_a_p2c_clk_p  
set_property IOSTANDARD LVCMOS18 [get_ports ZmodDcoClk_0]; 

set_property IOSTANDARD DIFF_SSTL18_I [get_ports -filter { name =~ ZmodAdcClkIn* }];  
set_property PACKAGE_PIN N19 [get_ports ZmodAdcClkIn_p_0];  #IO_L14P_T2_SRCC Sch=syzygy_a_c2p_clk_p  
set_property PACKAGE_PIN N20 [get_ports ZmodAdcClkIn_n_0];  #IO_L14N_T2_SRCC Sch=syzygy_a_c2p_clk_n  
set_property SLEW SLOW [get_ports -filter { name =~ ZmodAdcClkIn* }]; 

#14 bit
set_property PACKAGE_PIN N22 [get_ports {dZmodADC_Data_0[0]}];  #IO_L16P_T2 Sch=syzygy_a_s[24]  
set_property PACKAGE_PIN L21 [get_ports {dZmodADC_Data_0[1]}];  #IO_L10P_T1 Sch=syzygy_a_s[22]  
set_property PACKAGE_PIN R16 [get_ports {dZmodADC_Data_0[2]}];  #IO_L24N_T3 Sch=syzygy_a_d_n[4]  
set_property PACKAGE_PIN J18 [get_ports {dZmodADC_Data_0[3]}];  #IO_L7P_T1 Sch=syzygy_a_d_p[6]  
set_property PACKAGE_PIN K18 [get_ports {dZmodADC_Data_0[4]}];  #IO_L7N_T1 Sch=syzygy_a_d_n[6]  
set_property PACKAGE_PIN L19 [get_ports {dZmodADC_Data_0[5]}];  #IO_L12N_T1_MRCC Sch=syzygy_a_s[16]  
set_property PACKAGE_PIN L18 [get_ports {dZmodADC_Data_0[6]}];  #IO_L12P_T1_MRCC Sch=syzygy_a_s[18]  
set_property PACKAGE_PIN L22 [get_ports {dZmodADC_Data_0[7]}];  #IO_L10N_T1 Sch=syzygy_a_s[20]  
set_property PACKAGE_PIN K20 [get_ports {dZmodADC_Data_0[8]}];  #IO_L11N_T1_SRCC Sch=syzygy_a_s[17]  
set_property PACKAGE_PIN P16 [get_ports {dZmodADC_Data_0[9]}];  #IO_L24P_T3 Sch=syzygy_a_d_p[4]  
set_property PACKAGE_PIN K19 [get_ports {dZmodADC_Data_0[10]}]; #IO_L11P_T1_SRCC Sch=syzygy_a_s[19]  
set_property PACKAGE_PIN J22 [get_ports {dZmodADC_Data_0[11]}]; #IO_L8N_T1 Sch=syzygy_a_s[21]  
set_property PACKAGE_PIN J21 [get_ports {dZmodADC_Data_0[12]}]; #IO_L8P_T1 Sch=syzygy_a_s[23]  
set_property PACKAGE_PIN P22 [get_ports {dZmodADC_Data_0[13]}]; #IO_L16N_T2 Sch=syzygy_a_s[25]  
set_property IOSTANDARD LVCMOS18 [get_ports -filter { name =~ dZmodADC_Data_0*}];  