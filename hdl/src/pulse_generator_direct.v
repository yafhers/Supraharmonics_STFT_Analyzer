
module pulse_generator_direct (
    // Interfaz AXI-Stream de Entrada
    input  wire [15:0] s_axi_tdata,
    input  wire        s_axi_tvalid,
    
    // Entrada de Referencia (Desde GPIO)
    input  wire [15:0] reference,
    
    // Interfaz AXI-Stream de Salida (Hacia el DDS Compiler)
    output wire [15:0] m_axi_tdata,
    output wire        m_axi_tvalid
);

    // 1. Paso directo del tvalid (Cero retardo)
    assign m_axi_tvalid = s_axi_tvalid;

    // 2. Comparador combinacional
    // Si la referencia del GPIO es mayor que el dato entrante, 
    // la salida es 2047. De lo contrario, es 0.
    //assign m_axi_tdata = ($signed(reference) > $signed(s_axi_tdata)) ? 16'd32000 : 16'd0;
    assign m_axi_tdata = ($signed(reference) > $signed(s_axi_tdata)) ? 16'd32000 : 16'd0;
endmodule
