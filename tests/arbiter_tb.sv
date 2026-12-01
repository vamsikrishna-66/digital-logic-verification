`timescale 1ns/1ps
module arbiter_tb #(parameter integer WIDTH = 4);
    logic [WIDTH-1:0] request, grant;
    integer vector_file, scan_status;
    string vector_path;

    fixed_priority_arbiter #(.WIDTH(WIDTH)) dut (.request(request), .grant(grant));

    initial begin
        if (!$value$plusargs("vectors=%s", vector_path))
            $fatal(1, "Missing +vectors");
        vector_file = $fopen(vector_path, "r");
        if (!vector_file)
            $fatal(1, "Unable to open vectors");

        scan_status = $fscanf(vector_file, "%h", request);
        while (scan_status == 1) begin
            #1;
            $display("VECTOR %h %h", request, grant);
            scan_status = $fscanf(vector_file, "%h", request);
        end
        if (scan_status != -1 && !$feof(vector_file))
            $fatal(1, "Invalid vector file");
        $fclose(vector_file);
        $finish;
    end
endmodule
