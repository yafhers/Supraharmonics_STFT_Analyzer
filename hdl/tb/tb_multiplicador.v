
`timescale 1ns / 1ps

module tb_multiplicador_dds;

// --- PARÁMETROS ---
    parameter WIDTH_DATA = 16;
    parameter WIDTH_P    = 16; 
    parameter CLK_PERIOD = 10; 

    // --- SEÑALES DE CONTROL ---
    reg clk;
    reg rst_n; // Algunos DDS requieren reset inicial

    // --- SEÑALES DDS 0 ---
    wire [WIDTH_DATA-1:0] dds0_data;
    wire                  dds0_valid;

    // --- SEÑALES DDS 1 ---
    wire [WIDTH_DATA-1:0] dds1_data;
    wire                  dds1_valid;

    // --- SEÑALES MULTIPLICADOR ---
    wire [WIDTH_P-1:0] p_output;
    // El tvalid del multiplicador debe ser el AND de los valids de entrada
    // ajustado por la latencia del core si es necesario.
    wire multiplier_valid_in;
    assign multiplier_valid_in = dds0_valid && dds1_valid;

    // --- GENERACIÓN DE RELOJ ---
    initial begin
        clk = 0;
        forever #(CLK_PERIOD/2) clk = ~clk;
    end

    // --- INSTANCIA DDS COMPILER 0 ---
    dds_compiler_0 dds_inst0 (
        .aclk(clk),
        .m_axis_data_tdata(dds0_data),
        .m_axis_data_tvalid(dds0_valid)
    );

    // --- INSTANCIA DDS COMPILER 1 ---
    dds_compiler_1 dds_inst1 (
        .aclk(clk),
        .m_axis_data_tdata(dds1_data),
        .m_axis_data_tvalid(dds1_valid)
    );

    // --- INSTANCIA DEL MULTIPLICADOR (PG108) ---
    // Configurado como Parallel Multiplier [cite: 83, 183]
    mult_gen_0 your_multiplier_inst (
        .CLK(clk),              // Entrada de reloj [cite: 115, 122]
        .A(dds0_data),          // Operando A [cite: 112, 122]
        .B(dds1_data),          // Operando B [cite: 114, 122]
        .P(p_output)            // Producto resultante [cite: 113, 132]
    );

    // --- LÓGICA DE SIMULACIÓN ---
    initial begin
        $display("Iniciando simulacion con Multiplier v12.0...");
        rst_n = 0;
        #(CLK_PERIOD * 10);
        rst_n = 1;

        // Dejar correr la simulación para observar las ondas senoidales
        #(CLK_PERIOD * 1000); 

        $display("Simulacion finalizada.");
        $stop;
    end

    // --- MONITOR DE CONSOLA ---
    always @(posedge clk) begin
        if (multiplier_valid_in) begin
            $display("Time=%0t | Sine1=%d | Sine2=%d | Product=%d", 
                      $time, 
                      $signed(dds0_data), 
                      $signed(dds1_data), 
                      $signed(p_output));
        end
    end

endmodule