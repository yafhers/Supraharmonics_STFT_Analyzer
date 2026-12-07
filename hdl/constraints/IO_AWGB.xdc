#DAC

set_property PACKAGE_PIN Y19 [get_ports {dZmodDAC_Data_0[0]}]; #IO_L11P_T1_SRCC Sch=syzygy_b_s[19]
set_property PACKAGE_PIN Y18 [get_ports {dZmodDAC_Data_0[1]}]; #IO_L12P_T1_MRCC Sch=syzygy_b_s[18]
set_property PACKAGE_PIN AB22 [get_ports {dZmodDAC_Data_0[2]}]; #IO_L7N_T1 Sch=syzygy_b_d_n[6] 
set_property PACKAGE_PIN AB20 [get_ports {dZmodDAC_Data_0[3]}]; #IO_L10N_T1 Sch=syzygy_b_s[20]
set_property PACKAGE_PIN AA18 [get_ports {dZmodDAC_Data_0[4]}];  #IO_L12N_T1_MRCC Sch=syzygy_b_s[16]
set_property PACKAGE_PIN AA19 [get_ports {dZmodDAC_Data_0[5]}];  #IO_L11N_T1_SRCC Sch=syzygy_b_s[17] 
set_property PACKAGE_PIN Y21 [get_ports {dZmodDAC_Data_0[6]}];   #IO_L9N_T1_DQS Sch=syzygy_b_d_n[7] 
set_property PACKAGE_PIN Y20 [get_ports {dZmodDAC_Data_0[7]}];   #IO_L9P_T1_DQS Sch=syzygy_b_d_p[7] 
set_property PACKAGE_PIN V15 [get_ports {dZmodDAC_Data_0[8]}];    #IO_L19N_T3_VREF Sch=syzygy_b_d_n[5]
set_property PACKAGE_PIN V14 [get_ports {dZmodDAC_Data_0[9]}];    #IO_L19P_T3 Sch=syzygy_b_d_p[5] 
set_property PACKAGE_PIN AB15 [get_ports {dZmodDAC_Data_0[10]}];  #IO_L24N_T3 Sch=syzygy_b_d_n[3] 
set_property PACKAGE_PIN AB14 [get_ports {dZmodDAC_Data_0[11]}];  #IO_L24P_T3 Sch=syzygy_b_d_p[3]
set_property PACKAGE_PIN W13 [get_ports {dZmodDAC_Data_0[12]}];   #IO_L20N_T3 Sch=syzygy_b_d_n[1]    
set_property PACKAGE_PIN V13 [get_ports {dZmodDAC_Data_0[13]}];   #IO_L20P_T3 Sch=syzygy_b_d_p[1] 
set_property IOSTANDARD LVCMOS18 [get_ports -filter { name =~ dZmodDAC_Data_0*}];

set_property PACKAGE_PIN W16 [get_ports ZmodDAC_ClkIn_0];  #IO_L14P_T2_SRCC Sch=syzygy_b_c2p_clk_p
set_property IOSTANDARD LVCMOS18 [get_ports ZmodDAC_ClkIn_0];
set_property PACKAGE_PIN W17 [get_ports ZmodDAC_ClkIO_0];    #IO_L13P_T2_MRCC Sch=syzygy_b_p2c_clk_p
set_property IOSTANDARD LVCMOS18 [get_ports ZmodDAC_ClkIO_0];

#DAC SPI
set_property PACKAGE_PIN Y14 [get_ports sZmodDAC_SDIO_0];  #IO_L22P_T3 Sch=syzygy_b_d_p[4]
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_SDIO_0];
set_property DRIVE 4 [get_ports sZmodDAC_SDIO_0];   
set_property PACKAGE_PIN AA14 [get_ports sZmodDAC_CS_0];    #IO_L22N_T3 Sch=syzygy_b_d_n[4]
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_CS_0];
set_property DRIVE 4 [get_ports sZmodDAC_CS_0];
set_property PACKAGE_PIN AA13 [get_ports sZmodDAC_SCLK_0];  #IO_L23N_T3 Sch=syzygy_b_d_n[2]   
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_SCLK_0];
set_property DRIVE 4 [get_ports sZmodDAC_SCLK_0];

set_property PACKAGE_PIN W15 [get_ports sZmodDAC_SetFS1_0];   #IO_L21P_T3_DQS Sch=syzygy_b_d_p[0] 
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_SetFS1_0];
set_property PACKAGE_PIN Y15 [get_ports sZmodDAC_SetFS2_0];   #IO_L21N_T3_DQS Sch=syzygy_b_d_n[0]
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_SetFS2_0];
set_property PACKAGE_PIN Y13 [get_ports sZmodDAC_Reset_0];     #IO_L23P_T3 Sch=syzygy_b_d_p[2] 
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_Reset_0];
set_property PACKAGE_PIN AA22 [get_ports sZmodDAC_EnOut_0];     #IO_L7P_T1 Sch=syzygy_b_d_p[6]
set_property IOSTANDARD LVCMOS18 [get_ports sZmodDAC_EnOut_0];
