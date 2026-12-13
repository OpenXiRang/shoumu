`timescale 1ns/1ps
module tl_xirang_bridge #(
  parameter int AW = 32,
  parameter int DW = 32,
  parameter int SW = 4
)(
  input  logic                clk,
  input  logic                rst_n,
  // TileLink-UL A channel
  input  logic                tl_a_valid,
  output logic                tl_a_ready,
  input  logic [2:0]          tl_a_opcode,
  input  logic [2:0]          tl_a_param,
  input  logic [1:0]          tl_a_size,
  input  logic [SW-1:0]       tl_a_source,
  input  logic [AW-1:0]       tl_a_address,
  input  logic [(DW/8)-1:0]   tl_a_mask,
  input  logic [DW-1:0]       tl_a_data,
  input  logic                tl_a_corrupt,
  // TileLink-UL D channel
  output logic                tl_d_valid,
  input  logic                tl_d_ready,
  output logic [2:0]          tl_d_opcode,
  output logic [1:0]          tl_d_param,
  output logic [1:0]          tl_d_size,
  output logic [SW-1:0]       tl_d_source,
  output logic                tl_d_sink,
  output logic                tl_d_denied,
  output logic [DW-1:0]       tl_d_data,
  output logic                tl_d_corrupt,
  // XiRang RegManager-compatible downstream
  output logic                xr_req_valid,
  input  logic                xr_req_ready,
  output logic                xr_req_write,
  output logic [AW-1:0]       xr_req_addr,
  output logic [DW-1:0]       xr_req_wdata,
  output logic [(DW/8)-1:0]   xr_req_wstrb,
  input  logic                xr_rsp_valid,
  output logic                xr_rsp_ready,
  input  logic [DW-1:0]       xr_rsp_rdata,
  input  logic                xr_rsp_err
);
  typedef enum logic [1:0] { S_IDLE, S_REQ, S_RSP, S_D } st_t;
  st_t st;
  logic          is_wr, is_rd, err_r;
  logic [1:0]    size_r;
  logic [SW-1:0] src_r;
  logic [AW-1:0] addr_r;
  logic [(DW/8)-1:0] mask_r;
  logic [DW-1:0] wdata_r, rdata_r;

  assign tl_a_ready   = (st == S_IDLE);
  assign xr_req_valid = (st == S_REQ);
  assign xr_req_write = is_wr;
  assign xr_req_addr  = addr_r;
  assign xr_req_wdata = wdata_r;
  assign xr_req_wstrb = mask_r;
  assign xr_rsp_ready = (st == S_RSP);

  assign tl_d_valid   = (st == S_D);
  assign tl_d_opcode  = is_rd ? 3'd1 : 3'd0;
  assign tl_d_param   = 2'd0;
  assign tl_d_size    = size_r;
  assign tl_d_source  = src_r;
  assign tl_d_sink    = 1'b0;
  assign tl_d_denied  = err_r;
  assign tl_d_data    = (is_rd && !err_r) ? rdata_r : '0;
  assign tl_d_corrupt = err_r && is_rd;

  wire logic legal_put = ((tl_a_opcode == 3'd0) || (tl_a_opcode == 3'd1)) && !tl_a_corrupt && (tl_a_param == 3'd0);
  wire logic legal_get = (tl_a_opcode == 3'd4);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      st <= S_IDLE;
      is_wr <= 1'b0; is_rd <= 1'b0; err_r <= 1'b0;
      size_r <= '0; src_r <= '0; addr_r <= '0;
      mask_r <= '0; wdata_r <= '0; rdata_r <= '0;
    end else begin
      case (st)
        S_IDLE: if (tl_a_valid) begin
          size_r  <= tl_a_size;
          src_r   <= tl_a_source;
          addr_r  <= tl_a_address;
          mask_r  <= tl_a_mask;
          wdata_r <= tl_a_data;
          if (legal_put || legal_get) begin
            is_wr <= legal_put;
            is_rd <= legal_get;
            err_r <= 1'b0;
            st    <= S_REQ;
          end else begin
            is_wr <= 1'b0;
            is_rd <= (tl_a_opcode == 3'd4);
            err_r <= 1'b1;
            st    <= S_D;
          end
        end
        S_REQ: if (xr_req_ready) st <= S_RSP;
        S_RSP: if (xr_rsp_valid) begin
          rdata_r <= xr_rsp_rdata;
          err_r   <= xr_rsp_err;
          st      <= S_D;
        end
        S_D: if (tl_d_ready) st <= S_IDLE;
        default: st <= S_IDLE;
      endcase
    end
  end
endmodule
