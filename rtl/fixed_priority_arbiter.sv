module fixed_priority_arbiter #(
    parameter integer WIDTH = 4
) (
    input  logic [WIDTH-1:0] request,
    output logic [WIDTH-1:0] grant
);
    // Request 0 has highest priority. A prefix of lower requests blocks each grant.
    assign grant[0] = request[0];
    for (genvar bit_index = 1; bit_index < WIDTH; bit_index++) begin : priority_grant
        assign grant[bit_index] = request[bit_index] && !(|request[bit_index-1:0]);
    end
endmodule
