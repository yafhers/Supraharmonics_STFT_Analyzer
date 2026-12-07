

module heterodyne_mixer_block #(
    parameter DATA_WIDTH = 16,
    parameter FRAC_BITS  = 15,          // Para aritmética Q1.15
    parameter INITIAL_PHASE_INC = 1208053, // Valor inicial de frecuencia
    parameter PHASE_STEP = 13422,          // Incremento por iteración
    parameter TOTAL_FRAMES = 1024       // Cantidad de barridos
)(
    // --- Control General ---
    input  wire clk,
    input  wire aresetn,
    input  wire enable,                 // Pulso global de inicio (Start System)
    
    // --- Interfaz con RAM Reader ---
    // Recibimos datos del buffer
    input  wire signed [DATA_WIDTH-1:0] data_in,     // Desde RAM Reader
    input  wire tvalid_in,              // Desde RAM Reader
    input  wire tlast_in,               // Desde RAM Reader (fin de paquete)
    // Controlamos al RAM Reader
    output reg  syn_reader,             // Conectado al 'enable' del RAM Reader
    
    // --- Interfaz con DDS Compiler ---
    // Recibimos la portadora local
    input  wire signed [DATA_WIDTH-1:0] data_dds,    // Seno/Coseno del DDS
    input  wire tvalid_dds,             // Validez del DDS
    // Controlamos la frecuencia del DDS
    output reg  [31:0] phase_increment, // Hacia la configuración del DDS
    
    // --- Salidas hacia Detector de Envolvente ---
    output reg  signed [DATA_WIDTH-1:0] data_out,
    output reg  tvalid_out,
    output reg  tlast_out,
    
    // --- Estado (Debug) ---
    output reg  busy
);

    // --- Definición de Estados de la FSM ---
    localparam STATE_IDLE        = 3'd0;
    localparam STATE_SETUP_FREQ  = 3'd1;
    localparam STATE_TRIGGER_RAM = 3'd2;
    localparam STATE_PROCESS     = 3'd3;
    localparam STATE_NEXT_STEP   = 3'd4;

    reg [2:0] state;
    reg [10:0] loop_counter; // Contador hasta 1024
    reg enable_prev;

    // --- Señales Internas para Multiplicación ---
    reg signed [2*DATA_WIDTH-1:0] product_temp;
    reg valid_delayed;
    reg last_delayed;
    
    // Detectar flanco de subida de enable global
    wire enable_rising = (enable && !enable_prev);

    // --- Proceso Principal (FSM y Control) ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            state           <= STATE_IDLE;
            syn_reader      <= 1'b0;
            phase_increment <= INITIAL_PHASE_INC;
            loop_counter    <= 11'd0;
            busy            <= 1'b0;
            enable_prev     <= 1'b0;
        end else begin
            enable_prev <= enable;

            case (state)
                STATE_IDLE: begin
                    busy <= 1'b0;
                    syn_reader <= 1'b0;
                    loop_counter <= 11'd0;
                    
                    if (enable_rising) begin
                        state <= STATE_SETUP_FREQ;
                        phase_increment <= INITIAL_PHASE_INC; // Resetear frecuencia inicial
                        busy <= 1'b1;
                    end
                end

                STATE_SETUP_FREQ: begin
                    // Estado para asegurar que el DDS reciba el cambio de fase
                    // (Aquí se podría añadir lógica AXI-Stream Config si el DDS lo requiere)
                    busy <= 1'b1;
                    state <= STATE_TRIGGER_RAM;
                end

                STATE_TRIGGER_RAM: begin
                    // Enviamos un pulso de 1 ciclo para activar el RAM Reader
                    syn_reader <= 1'b1; 
                    state <= STATE_PROCESS;
                end

                STATE_PROCESS: begin
                    // Bajamos el trigger inmediatamente
                    syn_reader <= 1'b0;
                    
                    // Esperamos a que termine de llegar todo el frame desde la RAM
                    // La señal clave es tlast_out (que viene de tlast_in procesado)
                    // Sin embargo, para cambiar de estado miramos la entrada tlast_in
                    // para preparar el siguiente paso apenas termine la lectura.
                    if (tlast_in && tvalid_in) begin
                        state <= STATE_NEXT_STEP;
                    end
                end

                STATE_NEXT_STEP: begin
                    // Verificamos si completamos las 1024 iteraciones
                    if (loop_counter == TOTAL_FRAMES - 1) begin
                        state <= STATE_IDLE; // Terminamos todo el trabajo
                    end else begin
                        // Preparamos siguiente iteración
                        loop_counter <= loop_counter + 1;
                        phase_increment <= phase_increment + PHASE_STEP;
                        state <= STATE_SETUP_FREQ; // Volvemos a empezar
                    end
                end
                
                default: state <= STATE_IDLE;
            endcase
        end
    end

    // --- Proceso de Multiplicación (Datapath) ---
    always @(posedge clk or negedge aresetn) begin
        if (!aresetn) begin
            product_temp  <= 0;
            data_out      <= 0;
            tvalid_out    <= 0;
            tlast_out     <= 0;
            valid_delayed <= 0;
            last_delayed  <= 0;
        end else begin
            // 1. Etapa de Multiplicación
            // Solo multiplicamos si ambos datos son válidos
            // (Asumimos que el DDS siempre escupe datos, pero validamos con la RAM que es la que manda el flujo)
            if (tvalid_in) begin 
                product_temp <= data_in * data_dds;
            end
            
            // Retrasamos las señales de control para que coincidan con la latencia de multiplicación (1 ciclo)
            valid_delayed <= (tvalid_in && tvalid_dds); // AND lógico por seguridad
            last_delayed  <= tlast_in;

            // 2. Etapa de Salida y Shifting (Recorte)
            // Formato Q1.15 * Q1.15 = Q2.30.
            // Para volver a Q1.15, desplazamos 15 bits a la derecha.
            data_out   <= product_temp >>> FRAC_BITS;
            
            // Pasamos las señales de control sincronizadas
            tvalid_out <= valid_delayed;
            tlast_out  <= last_delayed;
        end
    end

endmodule
