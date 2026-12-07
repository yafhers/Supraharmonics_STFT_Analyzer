
module digital_process_block #(
    parameter DATA_WIDTH = 16,
    parameter FRAC_BITS  = 15   
)(
    input  wire clk,
    input  wire aresetn,        
    
    // Interfaz de Entrada
    input  wire t_valid,        
    input  wire t_last_in,      // NUEVO: Indica el fin del frame actual
    input  wire signed [DATA_WIDTH-1:0] signal_data,
    
    // Parámetros de Configuración
    input  wire signed [DATA_WIDTH-1:0] k1, // Ganancia de ataque
    input  wire signed [DATA_WIDTH-1:0] k2, // Factor de decaimiento
    
    // Interfaz de Salida
    output reg  signed [DATA_WIDTH-1:0] signal_out,
    output reg  t_valid_out,
    output reg  t_last_out      // NUEVO: Propaga el fin de frame
);

    // --- 1. Etapa de Rectificación ---
    wire signed [DATA_WIDTH-1:0] data_rectified;
    assign data_rectified = (signal_data[DATA_WIDTH-1]) ? {DATA_WIDTH{1'b0}} : signal_data;

    // --- Señales internas ---
    reg signed [2*DATA_WIDTH-1:0] mult_k1;
    reg signed [2*DATA_WIDTH-1:0] mult_k2;
    
    reg signed [DATA_WIDTH-1:0] next_val_decay;
    reg signed [DATA_WIDTH-1:0] next_val_attack;
    
    // --- Lógica de Reset de Estado entre Frames ---
    // Esta bandera recordará si el dato ANTERIOR fue un 'tlast'.
    reg reset_next_state; 
    
    // Variable para determinar qué valor previo usar (Memoria real o 0)
    reg signed [DATA_WIDTH-1:0] prev_state_value;

    // --- Proceso Principal ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            signal_out       <= {DATA_WIDTH{1'b0}};
            t_valid_out      <= 1'b0;
            t_last_out       <= 1'b0;
            reset_next_state <= 1'b0; // Empezamos limpios
        end else begin
            
            // Si el bloque anterior pausa el envío (t_valid=0), mantenemos estado y salidas
            if (t_valid) begin
                
                // [Lógica Crítica]: Decidir el valor del estado anterior
                // Si la bandera reset_next_state está activa, forzamos el "pasado" a 0.
                // Si no, usamos el valor real almacenado en signal_out.
                if (reset_next_state) begin
                    prev_state_value = {DATA_WIDTH{1'b0}};
                end else begin
                    prev_state_value = signal_out;
                end

                // 1. Cálculos usando 'prev_state_value' en lugar de 'signal_out' directo
                mult_k2 = (prev_state_value * k2); 
                mult_k1 = (data_rectified * k1);
                
                next_val_decay  = mult_k2 >>> FRAC_BITS;
                // Ecuación: prev_state + k1 * signal_data(n)
                next_val_attack = prev_state_value + (mult_k1 >>> FRAC_BITS);

                // 2. Comparación y Selección
                if (data_rectified <= prev_state_value) begin
                    signal_out <= next_val_decay;
                end else begin
                    signal_out <= next_val_attack;
                end
                
                // 3. Manejo de señales de Control
                t_valid_out <= 1'b1;
                t_last_out  <= t_last_in; // Pasamos el tlast sincronizado con el dato

                // 4. Actualización de la bandera de Reset
                // Si el dato actual ES el último (t_last_in), marcamos que 
                // la PRÓXIMA vez que entremos aquí, debemos resetear el estado.
                if (t_last_in) begin
                    reset_next_state <= 1'b1;
                end else begin
                    reset_next_state <= 1'b0;
                end

            end else begin
                // Si t_valid baja, invalidamos la salida por seguridad
                t_valid_out <= 1'b0;
                t_last_out  <= 1'b0;
                // NO cambiamos signal_out ni reset_next_state, congelamos el estado
            end
        end
    end

endmodule