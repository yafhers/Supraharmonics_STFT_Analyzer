
module mechanical_meter_block #(
    parameter DATA_WIDTH = 16,
    parameter FRAC_BITS  = 15    // Formato Q1.15
)(
    input  wire clk,
    input  wire aresetn,
    
    // --- Entradas de Datos ---
    input  wire t_valid,
    input  wire t_last_in,       // Indica el final del frame entrante
    input  wire signed [DATA_WIDTH-1:0] signal_data,
    
    // --- Parámetros ---
    input  wire signed [DATA_WIDTH-1:0] k3, 
    
    // --- Salidas de Señal ---
    output reg  signed [DATA_WIDTH-1:0] meter_out,
    output reg  t_valid_out,
    output reg  t_last_out,      // Propaga el fin de frame
    
    // --- Salidas de Estadísticas (Max Value) ---
    output reg  signed [DATA_WIDTH-1:0] max_value_out, // Valor máximo del frame
    output reg  max_valid_out    // Pulso válido SOLO al final del frame
);

    // --- Constantes y Señales Auxiliares ---
    localparam signed [16:0] UNITY = 17'd32768; 
    
    wire signed [16:0] sub_temp;
    wire signed [DATA_WIDTH-1:0] one_minus_k3;

    // Variables internas para cálculos
    reg signed [2*DATA_WIDTH-1:0] mult_feedback;
    reg signed [2*DATA_WIDTH-1:0] mult_input;
    
    // Variable temporal para el valor calculado (antes de guardarlo en el registro)
    reg signed [DATA_WIDTH-1:0] next_meter_val;
    
    // Lógica de Estado y Reset
    reg reset_next_state;
    reg signed [DATA_WIDTH-1:0] prev_state_value;
    
    // Registro para rastrear el máximo interno
    reg signed [DATA_WIDTH-1:0] current_max;

    // --- Lógica Combinacional: (1 - k3) ---
    assign sub_temp = UNITY - k3;
    assign one_minus_k3 = sub_temp[15:0];

    // --- Proceso Principal ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            meter_out        <= {DATA_WIDTH{1'b0}};
            t_valid_out      <= 1'b0;
            t_last_out       <= 1'b0;
            
            max_value_out    <= {DATA_WIDTH{1'b0}};
            max_valid_out    <= 1'b0;
            current_max      <= {DATA_WIDTH{1'b0}}; // Resetear máximo a 0 (o min negativo)
            
            reset_next_state <= 1'b0;
        end else begin
            
            if (t_valid) begin
                // --- 1. Gestión de Memoria (Reset entre Frames) ---
                if (reset_next_state) begin
                    prev_state_value = {DATA_WIDTH{1'b0}}; // Nuevo frame, empezamos de 0
                end else begin
                    prev_state_value = meter_out;          // Continuamos frame, usamos valor anterior
                end

                // --- 2. Cálculo del Filtro (Mecánica) ---
                // Ecuación: next = k3*prev + (1-k3)*input
                mult_feedback = prev_state_value * k3;
                mult_input    = signal_data * one_minus_k3;
                
                // Resultado calculado para ESTE ciclo
                next_meter_val = (mult_feedback >>> FRAC_BITS) + (mult_input >>> FRAC_BITS);
                
                // Actualizar salida principal
                meter_out   <= next_meter_val;
                t_valid_out <= 1'b1;
                t_last_out  <= t_last_in;

                // --- 3. Lógica del Buscador de Máximos (Peak Detector) ---
                if (reset_next_state) begin
                    // Si es el PRIMER dato del frame, este es el máximo actual forzosamente
                    current_max <= next_meter_val;
                end else begin
                    // Si no es el primero, comparamos con el histórico
                    if (next_meter_val > current_max) begin
                        current_max <= next_meter_val;
                    end
                    // Si es menor, mantenemos current_max como está
                end

                // --- 4. Salida del Valor Máximo ---
                // Solo queremos validar la salida del máximo cuando termina el frame
                if (t_last_in) begin
                    // IMPORTANTE: Debemos comparar también el dato ACTUAL antes de enviar
                    // Si el último dato del frame resulta ser mayor que el acumulado, enviamos ese.
                    if (next_meter_val > current_max) begin
                        max_value_out <= next_meter_val;
                    end else begin
                        max_value_out <= current_max;
                    end
                    max_valid_out <= 1'b1;
                    
                    // Preparamos reset para el siguiente ciclo
                    reset_next_state <= 1'b1;
                end else begin
                    max_valid_out <= 1'b0;
                    reset_next_state <= 1'b0;
                end

            end else begin
                // Standby (No hay datos válidos)
                t_valid_out   <= 1'b0;
                t_last_out    <= 1'b0;
                max_valid_out <= 1'b0;
            end
        end
    end

endmodule