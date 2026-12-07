`timescale 1ns / 1ps

module iq_integrate_dump #(
    parameter DATA_WIDTH = 16
)(
    input  wire clk,
    input  wire aresetn,
    
    // --- Entrada (Concatenada) ---
    // Bits [31:16] = In-Phase (I)
    // Bits [15:0]  = Quadrature (Q)
    input  wire [2*DATA_WIDTH-1:0] data_in,
    input  wire t_valid_in,
    input  wire t_last_in,
    
    // --- Control Dinámico ---
    // Define cuántas muestras acumular antes de soltar un dato.
    // Ej: 10, 64, 100. (Recomendado potencias de 2 si se quiere optimizar división)
    input  wire [15:0] integration_time, 
    
    // --- Salida (Magnitud Procesada) ---
    output reg  [DATA_WIDTH-1:0] mag_out,
    output reg  t_valid_out,
    output reg  t_last_out
);

    // --- Definición de Estados ---
    localparam STATE_ACCUMULATE = 2'd0;
    localparam STATE_CALC_MAG   = 2'd1;
    localparam STATE_NORMALIZE  = 2'd2;
    localparam STATE_OUTPUT     = 2'd3;

    reg [1:0] state;

    // --- Señales Internas ---
    // Separamos I y Q de la entrada
    wire signed [DATA_WIDTH-1:0] i_sample;
    wire signed [DATA_WIDTH-1:0] q_sample;
    
    assign i_sample = data_in[31:16]; // MSB es I (Convención usual)
    assign q_sample = data_in[15:0];  // LSB es Q

    // Acumuladores
    // Necesitamos bits extra para evitar desbordamiento (Overflow).
    // Si sumamos 65535 muestras de 16 bits, necesitamos ~32 bits.
    // Usamos 40 bits para seguridad total.
    reg signed [39:0] accum_i;
    reg signed [39:0] accum_q;
    
    reg [15:0] sample_counter;
    reg t_last_latched; // Para recordar si llegó un t_last durante la integración

    // Variables para cálculo de magnitud
    reg signed [39:0] abs_i, abs_q;
    reg signed [39:0] max_val, min_val;
    reg signed [39:0] mag_approx;

    // --- Proceso Principal ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            state           <= STATE_ACCUMULATE;
            accum_i         <= 0;
            accum_q         <= 0;
            sample_counter  <= 0;
            mag_out         <= 0;
            t_valid_out     <= 0;
            t_last_out      <= 0;
            t_last_latched  <= 0;
        end else begin
            case (state)
                
                // 1. ESTADO DE ACUMULACIÓN (INTEGRATE)
                STATE_ACCUMULATE: begin
                    t_valid_out <= 0;
                    t_last_out  <= 0;

                    if (t_valid_in) begin
                        // Suma Vectorial (I con I, Q con Q)
                        accum_i <= accum_i + i_sample;
                        accum_q <= accum_q + q_sample;
                        
                        // Detectar t_last (Fin de paquete global)
                        if (t_last_in) t_last_latched <= 1'b1;

                        // Control del contador
                        // Si llegamos al tiempo de integración O si llega un t_last (dump forzado)
                        if (sample_counter >= integration_time - 1 || t_last_in) begin
                            state <= STATE_CALC_MAG;
                        end else begin
                            sample_counter <= sample_counter + 1;
                        end
                    end
                end

                // 2. ESTADO DE CÁLCULO DE MAGNITUD (Valor Absoluto + Max/Min)
                STATE_CALC_MAG: begin
                    // Valor Absoluto de los ACUMULADOS
                    // Nota: Aquí es donde ocurre el filtrado. Si la señal rotó, 
                    // accum_i y accum_q serán pequeños.
                    abs_i <= (accum_i < 0) ? -accum_i : accum_i;
                    abs_q <= (accum_q < 0) ? -accum_q : accum_q;
                    
                    state <= STATE_NORMALIZE;
                end

                // 3. ESTADO DE NORMALIZACIÓN Y APROXIMACIÓN (Alpha Max + Beta Min)
                STATE_NORMALIZE: begin
                    // Paso A: Determinar Max y Min
                    if (abs_i > abs_q) begin
                        max_val = abs_i;
                        min_val = abs_q;
                    end else begin
                        max_val = abs_q;
                        min_val = abs_i;
                    end

                    // Paso B: Aproximación Mag = Max + 0.375 * Min
                    // 0.375 = 1/4 + 1/8 (shifts >> 2 y >> 3)
                    mag_approx = max_val + (min_val >>> 2) + (min_val >>> 3);

                    // Paso C: División (Promedio)
                    // Importante: La división consume recursos. 
                    // Si integration_time es 1, pasamos directo.
                    // Si integration_time > 1, dividimos.
                    if (integration_time > 0)
                        mag_approx = mag_approx / integration_time; // Vivado sintetizará un divisor
                    
                    state <= STATE_OUTPUT;
                end

                // 4. ESTADO DE SALIDA (DUMP)
                STATE_OUTPUT: begin
                    // Saturación a 16 bits (por seguridad)
                    if (mag_approx > {DATA_WIDTH{1'b1}}) // Si es > 65535
                        mag_out <= {DATA_WIDTH{1'b1}};
                    else
                        mag_out <= mag_approx[DATA_WIDTH-1:0];

                    t_valid_out <= 1'b1;
                    
                    // Si hubo un t_last durante la integración, lo soltamos ahora
                    if (t_last_latched) begin
                        t_last_out <= 1'b1;
                        t_last_latched <= 0; // Limpiar flag
                    end else begin
                        t_last_out <= 1'b0;
                    end

                    // Resetear acumuladores para el siguiente bloque
                    accum_i <= 0;
                    accum_q <= 0;
                    sample_counter <= 0;
                    
                    state <= STATE_ACCUMULATE;
                end

            endcase
        end
    end

endmodule
