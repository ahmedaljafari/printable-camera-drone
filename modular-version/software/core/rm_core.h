/* Reconfigurable modules: decision logic shared by all boards. C99, no memory allocation, no hardware access.
 * The board program reads the inputs, calls the *_step function every millisecond or slower, and copies the outputs to the pins.
 * Draft: tested only in simulation. */
#ifndef RM_CORE_H
#define RM_CORE_H
#include <stdint.h>
#ifdef _WIN32
#define RM_API __declspec(dllexport)
#else
#define RM_API
#endif

/* ---- messages ---- */
enum { RM_ID_HELLO = 0x210, RM_ID_ACCEPT = 0x211, RM_ID_HEARTBEAT = 0x212, RM_ID_SENSOR = 0x213 };
enum { RM_TYPE_NONE = 0, RM_TYPE_SENSOR = 1, RM_TYPE_ACTUATION = 2 };
#define RM_VERSION 1
typedef struct { uint32_t id; uint8_t len; uint8_t data[64]; } rm_frame;
typedef struct { uint32_t serial; uint8_t type, version; uint16_t max_ma, vmin_dv, vmax_dv; } rm_info;
RM_API void rm_hello_pack(const rm_info *i, rm_frame *f);
RM_API int rm_hello_unpack(const rm_frame *f, rm_info *i);              /* 1 = valid */

/* ---- power module: recognises the module below and controls its supply ---- */
enum { RM_H_ABSENT, RM_H_DETECTED, RM_H_WAKE, RM_H_POWER, RM_H_RUN, RM_H_FAULT };
enum { RM_E_NONE, RM_E_ID, RM_E_NO_HELLO, RM_E_TYPE, RM_E_VERSION, RM_E_POWER, RM_E_VOLTAGE, RM_E_V5, RM_E_SWITCH, RM_E_NO_POWER, RM_E_LOST, RM_E_HOT, RM_E_CURRENT, RM_E_BATTERY, RM_E_CHANGED };
typedef struct { uint8_t allowed_types; uint16_t budget_ma; } rm_profile; /* bit n of allowed_types = type n allowed */
typedef struct { uint32_t t_ms; uint16_t id_adc; uint8_t v5_fault, sw_fault, sw_good, motor_alive, clear; uint16_t bus_ma, vbat_dv; int16_t temp_dc; } rm_host_in;
typedef struct { uint8_t v5_en, chain_en, vplus_en, motor_allowed, send_accept, warn; } rm_host_out;
typedef struct { rm_profile p; uint8_t state, error, type; uint32_t t_state, t_seen, t_heart, t_last; float i2; rm_info info; uint8_t have_info, absent_n; } rm_host;
RM_API int rm_id_type(uint16_t adc);                                    /* type, 0 = nothing there, -1 = not valid */
RM_API void rm_host_init(rm_host *h, const rm_profile *p);
RM_API void rm_host_rx(rm_host *h, const rm_frame *f, uint32_t t_ms);
RM_API void rm_host_step(rm_host *h, const rm_host_in *in, rm_host_out *out);

/* ---- sensor module ---- */
enum { RM_S_HELLO, RM_S_WAIT_SUPPLY, RM_S_RUN };
typedef struct { uint32_t t_ms; uint8_t enable, sens_ok, accepted; } rm_node_in;
typedef struct { uint8_t send_hello, send_heartbeat, sensor_pins_on; } rm_node_out;
typedef struct { uint8_t state; uint32_t t_state, t_tx; uint8_t started; } rm_node;
RM_API void rm_node_init(rm_node *n);
RM_API void rm_node_step(rm_node *n, const rm_node_in *in, rm_node_out *out);
/* landing: information only, it never stops the flight motors */
typedef struct { float dist_mm; uint32_t t_dist, t_still; uint8_t near_seen, landed; } rm_land;
RM_API void rm_land_init(rm_land *l);
RM_API int rm_land_step(rm_land *l, uint32_t t_ms, int dist_valid, float dist_mm, float accel_g, float gyro_dps);

/* ---- radio link watch: only listens. Counts expected packets and asks for the safe mode when the link is lost ---- */
enum { RM_L_WAIT, RM_L_OK, RM_L_WEAK, RM_L_LOST };
typedef struct { uint16_t period_ms, lost_ms, back_ms; float quality; uint32_t t_rx, t_slot, t_good; uint8_t state, got; } rm_link;
RM_API void rm_link_init(rm_link *l, uint16_t period_ms, uint16_t lost_ms, uint16_t back_ms);
RM_API void rm_link_rx(rm_link *l, uint32_t t_ms);                       /* one valid packet arrived */
RM_API int rm_link_step(rm_link *l, uint32_t t_ms);                      /* state; LOST = go to the safe mode */

/* ---- turning motor (mjbots moteus controller) ---- */
enum { RM_M_STOP, RM_M_HOLD, RM_M_MOVE, RM_M_FAULT };
enum { RM_ME_NONE, RM_ME_NO_REPLY, RM_ME_DRIVER, RM_ME_LIMIT, RM_ME_HOT, RM_ME_FOLLOW };
typedef struct { float min_deg, max_deg, max_dps, max_dps2, max_nm, max_error_deg; } rm_limits;
typedef struct { uint8_t valid, mode, fault; float pos_deg, vel_dps, torque_nm, volts, temp_c; } rm_motor_reply;
typedef struct { rm_limits l; uint8_t state, error, servo_id, seen; float target, pos, vel; uint32_t t_last, t_reply, t_cmd, t_follow, t_start; rm_motor_reply r; } rm_motor;
RM_API void rm_moteus_command(uint8_t servo, float pos_deg, float vel_dps, float ff_nm, rm_frame *f);  /* the layout of the maker's example */
RM_API void rm_moteus_command_limited(uint8_t servo, float pos_deg, float vel_dps, float max_nm, rm_frame *f);
RM_API void rm_moteus_stop(uint8_t servo, rm_frame *f);
RM_API void rm_moteus_parse(const rm_frame *f, uint8_t servo, rm_motor_reply *r);
RM_API void rm_motor_init(rm_motor *m, const rm_limits *l, uint8_t servo);
RM_API int rm_motor_start(rm_motor *m, uint32_t t_ms);                   /* a separate start is always needed */
RM_API int rm_motor_target(rm_motor *m, float deg, uint32_t t_ms);       /* repeat at least every 500 ms while moving */
RM_API void rm_motor_stop(rm_motor *m);
RM_API void rm_motor_rx(rm_motor *m, const rm_frame *f, uint32_t t_ms);
RM_API void rm_motor_step(rm_motor *m, int allowed, uint32_t t_ms, rm_frame *tx);

/* ---- short test move: finds load and friction by least squares, input for the learned models ---- */
#define RM_NP 6
#define RM_NF 10
typedef struct { double a[RM_NP][RM_NP], b[RM_NP], yy; float err2, rough, w1, w2, peak, sum[4], last[4]; uint32_t n, k, raw; } rm_ident;
RM_API void rm_ident_init(rm_ident *s);
RM_API void rm_ident_add(rm_ident *s, float t_s, float pos_rad, float vel_rad_s, float torque_nm, float error_rad);
RM_API int rm_ident_features(const rm_ident *s, float out[RM_NF]);       /* inertia, damping, friction, gravity, offset, residual, error, peak, residual share, rattle */
#endif
