`timescale 1ns / 1ps

module tb_process_with_dds;

    // --- 1. Definición de Señales ---
    reg clk;
    reg aresetn;
    
    // Señales de configuración del filtro (Constantes o variables)
    reg signed [15:0] k1; // Ganancia de ataque
    reg signed [15:0] k2; // Factor de decaimiento
    
    // Señales de conexión entre DDS y tu Bloque
    wire signed [15:0] dds0_data;
    wire dds0_valid;
    
    // Señales de salida final
    wire signed [15:0] signal_out;
    wire valid_out;

    // --- 2. Generación de Reloj (100 MHz ejemplo) ---
    initial begin
        clk = 0;
        forever #5 clk = ~clk; // Periodo de 10ns
    end

    // --- 3. Configuración Inicial (Reset y Coeficientes) ---
    initial begin
        // Inicialización
        aresetn = 0;
        k1 = 16'd0;
        k2 = 16'd0;
        
        // Esperar 100ns y soltar el reset
        #100;
        aresetn = 1;

        // --- Configuración de Coeficientes (Formato Q1.15) ---
        // Rango: -32768 a +32767 representa -1.0 a +0.999
        
        // k1 (Ataque): Controla qué tanto sube la señal cuando entra un dato nuevo.
        // Valor 0.25 -> 0.25 * 32768 = 8192
        k1 = 16'd926; 

        // k2 (Decaimiento): Debe ser menor a 1.0 para que la señal baje con el tiempo.
        // Valor 0.95 -> 0.95 * 32768 = 31130
        // Un valor muy cercano a 32767 hará que el decaimiento sea muy lento.
        k2 = 16'd32695; 
    end

    // --- 4. Instancia del DDS Compiler (IP de Xilinx) ---
    // Nota: Asegúrate de que el IP esté generado en tu proyecto con estos nombres de puerto.
    dds_compiler_0 dds_inst0 (
        .aclk(clk),
        .m_axis_data_tdata(dds0_data),   // Conectado al wire intermedio
        .m_axis_data_tvalid(dds0_valid)  // Conectado al wire intermedio
    );

    // --- 5. Instancia de tu Bloque de Procesamiento ---
    digital_process_block #(
        .DATA_WIDTH(16),
        .FRAC_BITS(15)
    ) uut_process (
        .clk(clk),
        .aresetn(aresetn),
        .t_valid(dds0_valid),      // Usamos el valid del DDS
        .signal_data(dds0_data),   // Entrada viene del DDS
        .k1(k1),
        .k2(k2),
        .signal_out(signal_out),
        .t_valid_out(valid_out)
    );

    // --- 6. Control de Simulación ---
    initial begin
        // Correr la simulación el tiempo suficiente para ver varios ciclos de la onda
        #50000; 
        $finish;
    end

endmodule
