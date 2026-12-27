#include "rm_core.h"
#include <math.h>
#include <string.h>

static void p16(uint8_t *d, uint16_t v) { d[0] = (uint8_t)v; d[1] = (uint8_t)(v >> 8); }
static uint16_t g16(const uint8_t *d) { return (uint16_t)(d[0] | d[1] << 8); }
static float clampf(float x, float lo, float hi) { return x < lo ? lo : x > hi ? hi : x; }

/* ---------------- messages ---------------- */
void rm_hello_pack(const rm_info *i, rm_frame *f) {
    memset(f, 0, sizeof *f); f->id = RM_ID_HELLO; f->len = 16;
    f->data[0] = 'R'; f->data[1] = 'M'; f->data[2] = i->version; f->data[3] = i->type;
    p16(f->data + 4, (uint16_t)i->serial); p16(f->data + 6, (uint16_t)(i->serial >> 16));
    p16(f->data + 8, i->max_ma); p16(f->data + 10, i->vmin_dv); p16(f->data + 12, i->vmax_dv);
}
int rm_hello_unpack(const rm_frame *f, rm_info *i) {
    if (f->id != RM_ID_HELLO || f->len < 14 || f->data[0] != 'R' || f->data[1] != 'M') return 0;
    i->version = f->data[2]; i->type = f->data[3];
    i->serial = g16(f->data + 4) | (uint32_t)g16(f->data + 6) << 16;
    i->max_ma = g16(f->data + 8); i->vmin_dv = g16(f->data + 10); i->vmax_dv = g16(f->data + 12);
    return 1;
}

/* ---------------- power module ---------------- */
#define T_DEBOUNCE 50u
#define T_HELLO 1000u
#define T_SWITCH 200u
#define T_MOTOR 1500u
#define T_LOST 100u
#define I_LONG_A 3.7f      /* long-time limit of the closed box, estimate */
#define TAU_S 60.0f

/* 10 k to 3.3 V inside module P; the module's resistor to ground: 10 k = sensor, 22 k = actuation. Full scale 4095. */
int rm_id_type(uint16_t adc) {
    float r = adc / 4095.0f;
    if (r > 0.93f) return RM_TYPE_NONE;
    if (r > 0.45f && r < 0.55f) return RM_TYPE_SENSOR;
    if (r > 0.64f && r < 0.735f) return RM_TYPE_ACTUATION;
    return -1;
}
void rm_host_init(rm_host *h, const rm_profile *p) { memset(h, 0, sizeof *h); h->p = *p; }
static void go(rm_host *h, uint8_t s, uint32_t t) { h->state = s; h->t_state = t; }
static void fail(rm_host *h, uint8_t e, uint32_t t) { h->error = e; go(h, RM_H_FAULT, t); }

void rm_host_rx(rm_host *h, const rm_frame *f, uint32_t t) {
    if (f->id == RM_ID_HELLO && h->state == RM_H_WAKE) {
        rm_info i;
        if (rm_hello_unpack(f, &i)) { h->info = i; h->have_info = 1; h->t_heart = t; }
    } else if (f->id == RM_ID_HEARTBEAT && (h->state == RM_H_POWER || h->state == RM_H_RUN)) h->t_heart = t;
}
static uint8_t check(const rm_host *h, uint16_t vbat_dv) {
    const rm_info *i = &h->info;
    if (i->type != h->type) return RM_E_TYPE;
    if (i->version != RM_VERSION) return RM_E_VERSION;
    if (i->max_ma > h->p.budget_ma) return RM_E_POWER;
    if (vbat_dv < i->vmin_dv || vbat_dv > i->vmax_dv) return RM_E_VOLTAGE;
    return RM_E_NONE;
}
void rm_host_step(rm_host *h, const rm_host_in *in, rm_host_out *out) {
    uint32_t t = in->t_ms, dt = t - h->t_last, in_state;
    int id = rm_id_type(in->id_adc);
    memset(out, 0, sizeof *out);
    h->t_last = t;
    if (dt > 1000u) dt = 1000u;
    { float a = in->bus_ma / 1000.0f; h->i2 += (a * a - h->i2) * clampf(dt / 1000.0f / TAU_S, 0, 1); }

    /* removal wins over everything: two samples in a row without a module switch all off */
    if (id == RM_TYPE_NONE) { if (h->absent_n < 2) h->absent_n++; } else h->absent_n = 0;
    if (h->absent_n >= 2 && h->state != RM_H_ABSENT) { h->error = 0; h->type = 0; h->have_info = 0; go(h, RM_H_ABSENT, t); }
    in_state = t - h->t_state;

    switch (h->state) {
    case RM_H_ABSENT:
        if (id != RM_TYPE_NONE) { h->type = id > 0 ? (uint8_t)id : 0; go(h, RM_H_DETECTED, t); }
        break;
    case RM_H_DETECTED:                                   /* same reading for 50 ms */
        if (id == RM_TYPE_NONE) { h->type = 0; go(h, RM_H_ABSENT, t); break; }
        if ((id > 0 ? (uint8_t)id : 0) != h->type) { h->type = id > 0 ? (uint8_t)id : 0; h->t_state = t; break; }
        if (in_state < T_DEBOUNCE) break;
        if (h->type == 0) { fail(h, RM_E_ID, t); break; }
        if (!(h->p.allowed_types >> h->type & 1)) { fail(h, RM_E_TYPE, t); break; }
        h->have_info = 0; go(h, RM_H_WAKE, t);
        break;
    case RM_H_WAKE:
        if (in->v5_fault && in_state > 20u) { fail(h, RM_E_V5, t); break; }
        if (h->type == RM_TYPE_ACTUATION) {               /* the motor controller needs V+ before it can talk */
            if (in->vbat_dv < 110 || in->vbat_dv > 440) fail(h, RM_E_VOLTAGE, t);
            else if (in_state >= 20u) go(h, RM_H_POWER, t);
        } else if (h->have_info) {
            uint8_t e = check(h, in->vbat_dv);
            if (e) fail(h, e, t); else { h->t_heart = t; go(h, RM_H_POWER, t); }
        } else if (in_state > T_HELLO) fail(h, RM_E_NO_HELLO, t);
        break;
    case RM_H_POWER:
        if (in->sw_fault && in_state > 5u) { fail(h, RM_E_SWITCH, t); break; }
        if (h->type == RM_TYPE_ACTUATION) {
            if (in->sw_good && in->motor_alive) { h->t_heart = t; go(h, RM_H_RUN, t); }
            else if (!in->sw_good && in_state > T_SWITCH) fail(h, RM_E_NO_POWER, t);
            else if (in_state > T_MOTOR) fail(h, RM_E_NO_HELLO, t);
        } else {
            if (in->sw_good && t - h->t_heart < T_LOST) go(h, RM_H_RUN, t);
            else if (in_state > T_SWITCH) fail(h, in->sw_good ? RM_E_LOST : RM_E_NO_POWER, t);
        }
        break;
    case RM_H_RUN:
        if (h->type == RM_TYPE_ACTUATION && in->motor_alive) h->t_heart = t;
        if (in->sw_fault || !in->sw_good) fail(h, RM_E_SWITCH, t);
        else if (in->v5_fault) fail(h, RM_E_V5, t);
        else if (t - h->t_heart > T_LOST) fail(h, RM_E_LOST, t);
        else if (in->temp_dc > 950) fail(h, RM_E_HOT, t);
        else if (h->i2 > I_LONG_A * I_LONG_A * 1.05f) fail(h, RM_E_CURRENT, t);
        else if (in->vbat_dv < 170) fail(h, RM_E_BATTERY, t);
        else if (id != h->type) { if (id != RM_TYPE_NONE) fail(h, RM_E_CHANGED, t); }
        break;
    default:
        if (in->clear && in_state > 1000u) { h->error = 0; h->have_info = 0; go(h, RM_H_DETECTED, t); }
    }
    out->v5_en = out->chain_en = h->state == RM_H_WAKE || h->state == RM_H_POWER || h->state == RM_H_RUN;
    out->vplus_en = (h->state == RM_H_POWER || h->state == RM_H_RUN) && h->absent_n == 0;
    out->motor_allowed = h->state == RM_H_RUN && h->type == RM_TYPE_ACTUATION && h->absent_n == 0;
    out->send_accept = h->state >= RM_H_POWER && h->state <= RM_H_RUN && h->type == RM_TYPE_SENSOR;
    out->warn = h->state == RM_H_RUN && (in->temp_dc > 800 || h->i2 > I_LONG_A * I_LONG_A * 0.8f || in->vbat_dv < 198);
}

/* ---------------- sensor module ---------------- */
void rm_node_init(rm_node *n) { memset(n, 0, sizeof *n); }
void rm_node_step(rm_node *n, const rm_node_in *in, rm_node_out *out) {
    memset(out, 0, sizeof *out);
    if (!in->enable) { rm_node_init(n); return; }
    if (!n->started) { n->started = 1; n->t_state = in->t_ms; n->t_tx = in->t_ms - 1000u; }
    if (!in->accepted && n->state != RM_S_HELLO) { n->state = RM_S_HELLO; n->t_state = in->t_ms; }
    switch (n->state) {
    case RM_S_HELLO: if (in->accepted) { n->state = RM_S_WAIT_SUPPLY; n->t_state = in->t_ms; } break;
    case RM_S_WAIT_SUPPLY:                                /* 50 ms of stable sensor supply before any sensor pin is driven */
        if (!in->sens_ok) n->t_state = in->t_ms;
        else if (in->t_ms - n->t_state >= 50u) n->state = RM_S_RUN;
        break;
    default: if (!in->sens_ok) { n->state = RM_S_WAIT_SUPPLY; n->t_state = in->t_ms; }
    }
    if (n->state == RM_S_HELLO) { if (in->t_ms - n->t_tx >= 100u) { out->send_hello = 1; n->t_tx = in->t_ms; } }
    else if (in->t_ms - n->t_tx >= 20u) { out->send_heartbeat = 1; n->t_tx = in->t_ms; }
    out->sensor_pins_on = n->state == RM_S_RUN && in->sens_ok;
}
void rm_land_init(rm_land *l) { memset(l, 0, sizeof *l); l->dist_mm = 9999; }
int rm_land_step(rm_land *l, uint32_t t, int valid, float mm, float g, float dps) {
    if (valid) { l->dist_mm = mm; l->t_dist = t; if (mm < 80) l->near_seen = 1; else if (mm > 150) { l->near_seen = 0; l->landed = 0; } }
    /* below 20 mm the distance sensor is blind: close before, now still, and no reading that says otherwise */
    if (l->near_seen && fabsf(g - 1.0f) < 0.06f && dps < 4.0f && (l->dist_mm < 40 || t - l->t_dist > 200u)) {
        if (t - l->t_still >= 400u) l->landed = 1;
    } else { l->t_still = t; if (fabsf(g - 1.0f) > 0.25f) l->landed = 0; }
    return l->landed;
}

/* ---------------- radio link watch ---------------- */
void rm_link_init(rm_link *l, uint16_t p, uint16_t lost, uint16_t back) { memset(l, 0, sizeof *l); l->period_ms = p ? p : 1; l->lost_ms = lost; l->back_ms = back; }
void rm_link_rx(rm_link *l, uint32_t t) {
    if (l->state == RM_L_WAIT) { l->state = RM_L_OK; l->quality = 1; l->t_slot = l->t_good = t; }
    l->t_rx = t; l->got = 1;
}
int rm_link_step(rm_link *l, uint32_t t) {
    int n = 0;
    if (l->state == RM_L_WAIT) return l->state;
    while (t - l->t_slot >= l->period_ms && n++ < 1000) { l->quality += ((l->got ? 1.0f : 0.0f) - l->quality) * 0.05f; l->got = 0; l->t_slot += l->period_ms; }
    if (t - l->t_rx > l->lost_ms) { l->state = RM_L_LOST; l->t_good = t; return l->state; }
    if (l->quality < 0.8f) l->t_good = t;
    if (l->state == RM_L_LOST) { if (t - l->t_good >= l->back_ms) l->state = RM_L_OK; }    /* must stay good for a while */
    else if (l->quality < 0.7f) l->state = RM_L_WEAK;
    else if (l->quality > 0.85f) l->state = RM_L_OK;
    return l->state;
}

/* ---------------- motor ---------------- */
static int16_t i16r(float x) { x = roundf(x); return (int16_t)clampf(x, -32767, 32767); }
#define POS_LSB 0.036f     /* 0.0001 turn */
#define VEL_LSB 0.09f      /* 0.00025 turn per second */
static void frame(rm_frame *f, uint8_t servo) { memset(f, 0, sizeof *f); f->id = 0x8000u | servo; }
static uint8_t head(rm_frame *f, float pos, float vel, float ff) {
    uint8_t *d = f->data; d[0] = 0x01; d[1] = 0x00; d[2] = 0x0a; d[3] = 0x07; d[4] = 0x20;
    p16(d + 5, (uint16_t)i16r(pos / POS_LSB)); p16(d + 7, (uint16_t)i16r(vel / VEL_LSB)); p16(d + 9, (uint16_t)i16r(ff / 0.01f));
    return 11;
}
static uint8_t query(uint8_t *d, uint8_t n) { d[n++] = 0x14; d[n++] = 0x04; d[n++] = 0x00; d[n++] = 0x13; d[n++] = 0x0d; return n; }
static uint8_t pad(rm_frame *f, uint8_t n) {              /* CAN FD lengths; filler 0x50 */
    static const uint8_t L[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64}; unsigned i = 0;
    while (L[i] < n) i++;
    while (n < L[i]) f->data[n++] = 0x50;
    return n;
}
void rm_moteus_command(uint8_t s, float pos, float vel, float ff, rm_frame *f) { frame(f, s); f->len = query(f->data, head(f, pos, vel, ff)); }
void rm_moteus_command_limited(uint8_t s, float pos, float vel, float nm, rm_frame *f) {
    uint8_t n; frame(f, s); n = head(f, pos, vel, 0);
    f->data[n++] = 0x05; f->data[n++] = 0x25; p16(f->data + n, (uint16_t)i16r(nm / 0.01f)); n += 2;   /* register 0x025, maximum torque */
    f->len = pad(f, query(f->data, n));
}
void rm_moteus_stop(uint8_t s, rm_frame *f) { frame(f, s); f->data[0] = 0x01; f->data[1] = 0x00; f->data[2] = 0x00; f->len = query(f->data, 3); }
void rm_moteus_parse(const rm_frame *f, uint8_t servo, rm_motor_reply *r) {
    const uint8_t *d = f->data;
    memset(r, 0, sizeof *r);
    if (f->id != (uint32_t)servo << 8 || f->len < 16 || d[0] != 0x24 || d[1] != 0x04 || d[2] != 0x00 || d[11] != 0x23 || d[12] != 0x0d) return;
    r->mode = (uint8_t)g16(d + 3); r->pos_deg = (int16_t)g16(d + 5) * POS_LSB; r->vel_dps = (int16_t)g16(d + 7) * VEL_LSB;
    r->torque_nm = (int16_t)g16(d + 9) * 0.01f; r->volts = (int8_t)d[13] * 0.5f; r->temp_c = (int8_t)d[14]; r->fault = d[15]; r->valid = 1;
}
void rm_motor_init(rm_motor *m, const rm_limits *l, uint8_t servo) { memset(m, 0, sizeof *m); m->l = *l; m->servo_id = servo; }
static void mfail(rm_motor *m, uint8_t e) { m->state = RM_M_FAULT; m->error = e; m->vel = 0; }
int rm_motor_start(rm_motor *m, uint32_t t) {
    if (m->state == RM_M_HOLD || m->state == RM_M_MOVE) return 1;
    if (!m->r.valid || t - m->t_reply > 100u || m->r.mode == 1 || m->r.mode == 11) return 0;
    if (m->r.pos_deg < m->l.min_deg || m->r.pos_deg > m->l.max_deg) { mfail(m, RM_ME_LIMIT); return 0; }
    m->state = RM_M_HOLD; m->error = 0; m->pos = m->target = m->r.pos_deg; m->vel = 0; m->t_cmd = m->t_follow = m->t_last = m->t_start = t;
    return 1;
}
int rm_motor_target(rm_motor *m, float deg, uint32_t t) {
    if ((m->state != RM_M_HOLD && m->state != RM_M_MOVE) || !(deg >= m->l.min_deg && deg <= m->l.max_deg)) return 0;   /* also refuses NaN */
    m->target = deg; m->t_cmd = t; m->state = RM_M_MOVE; return 1;
}
void rm_motor_stop(rm_motor *m) { m->state = RM_M_STOP; m->error = 0; m->vel = 0; }
void rm_motor_rx(rm_motor *m, const rm_frame *f, uint32_t t) {
    rm_motor_reply r; rm_moteus_parse(f, m->servo_id, &r);
    if (r.valid) { m->r = r; m->t_reply = t; m->seen = 1; }
}
void rm_motor_step(rm_motor *m, int allowed, uint32_t t, rm_frame *tx) {
    float dt = clampf((t - m->t_last) / 1000.0f, 0, 0.05f);
    m->t_last = t;
    if (!allowed && m->state != RM_M_FAULT) { m->state = RM_M_STOP; m->vel = 0; }
    if (m->state == RM_M_HOLD || m->state == RM_M_MOVE) {
        if (t - m->t_reply > 100u) mfail(m, RM_ME_NO_REPLY);
        else if (m->r.mode == 1 || m->r.fault || (m->r.mode == 11)) mfail(m, RM_ME_DRIVER);
        else if (m->r.temp_c > 70) mfail(m, RM_ME_HOT);
        else if (m->r.pos_deg < m->l.min_deg - 3 || m->r.pos_deg > m->l.max_deg + 3) mfail(m, RM_ME_LIMIT);
        else if (fabsf(m->r.pos_deg - m->pos) <= m->l.max_error_deg) m->t_follow = t;
        else if (t - m->t_follow > 300u) mfail(m, RM_ME_FOLLOW);
    }
    if (m->state == RM_M_HOLD || m->state == RM_M_MOVE) {
        float d, v, stop;
        if (t - m->t_cmd > 500u) {                        /* no fresh command: brake smoothly, then hold */
            stop = m->vel * m->vel / (2 * m->l.max_dps2); m->target = clampf(m->pos + (m->vel < 0 ? -stop : stop), m->l.min_deg, m->l.max_deg); m->t_cmd = t;
        }
        d = m->target - m->pos;
        if (dt > 0) {
            float k = m->l.max_dps2 * dt;                 /* fastest speed from which steps of k still end exactly on the target */
            v = k * (sqrtf(0.25f + 2 * fabsf(d) / (k * dt)) - 0.5f); v = fminf(v, fminf(m->l.max_dps, fabsf(d) / dt)); if (d < 0) v = -v;
            m->vel = clampf(v, m->vel - k, m->vel + k);
            m->pos = clampf(m->pos + m->vel * dt, m->l.min_deg, m->l.max_deg);
            if (fabsf(m->target - m->pos) < 0.02f && fabsf(m->vel) < 1.0f) { m->pos = m->target; m->vel = 0; m->state = RM_M_HOLD; }
        }
        rm_moteus_command_limited(m->servo_id, m->pos, m->vel, m->l.max_nm, tx);
    } else rm_moteus_stop(m->servo_id, tx);
}

/* ---------------- load and friction from a short test move ---------------- */
void rm_ident_init(rm_ident *s) { memset(s, 0, sizeof *s); }
/* Four samples are averaged first: this keeps measuring noise out of the acceleration. */
void rm_ident_add(rm_ident *s, float t, float q, float w, float tq, float e) {
    if (s->raw >= 2) { float r = w - 2 * s->w1 + s->w2; s->rough += r * r; }
    s->w2 = s->w1; s->w1 = w; s->raw++;
    s->err2 += e * e; s->sum[0] += t; s->sum[1] += q; s->sum[2] += w; s->sum[3] += tq;
    if (++s->k < 4) return;
    { float m[4]; int i, j; for (i = 0; i < 4; i++) { m[i] = s->sum[i] / 4; s->sum[i] = 0; } s->k = 0;
      if (s->n && m[0] > s->last[0]) {
        float qm = 0.5f * (m[1] + s->last[1]), wm = 0.5f * (m[2] + s->last[2]), tm = 0.5f * (m[3] + s->last[3]); double x[RM_NP];
        x[0] = (m[2] - s->last[2]) / (m[0] - s->last[0]); x[1] = wm; x[2] = tanhf(wm / 0.05f); x[3] = sinf(qm); x[4] = cosf(qm); x[5] = 1;
        for (i = 0; i < RM_NP; i++) { for (j = 0; j < RM_NP; j++) s->a[i][j] += x[i] * x[j]; s->b[i] += x[i] * tm; }
        s->yy += (double)tm * tm; if (fabsf(tm) > s->peak) s->peak = fabsf(tm);
      }
      for (i = 0; i < 4; i++) s->last[i] = m[i];
      s->n++; }
}
int rm_ident_features(const rm_ident *s, float out[RM_NF]) {
    double m[RM_NP][RM_NP + 1], r2; int i, j, k, n = (int)s->n - 1;
    memset(out, 0, sizeof(float) * RM_NF);
    if (n < 30) return 0;
    for (i = 0; i < RM_NP; i++) { for (j = 0; j < RM_NP; j++) m[i][j] = s->a[i][j] + (i == j ? 1e-6 * s->a[i][i] + 1e-9 : 0); m[i][RM_NP] = s->b[i]; }
    for (i = 0; i < RM_NP; i++) {                         /* elimination with row exchange */
        int p = i; for (k = i + 1; k < RM_NP; k++) if (fabs(m[k][i]) > fabs(m[p][i])) p = k;
        if (fabs(m[p][i]) < 1e-15) return 0;
        for (j = 0; j <= RM_NP; j++) { double t = m[i][j]; m[i][j] = m[p][j]; m[p][j] = t; }
        for (k = 0; k < RM_NP; k++) if (k != i) { double q = m[k][i] / m[i][i]; for (j = i; j <= RM_NP; j++) m[k][j] -= q * m[i][j]; }
    }
    { double c[RM_NP]; r2 = s->yy; for (i = 0; i < RM_NP; i++) { c[i] = m[i][RM_NP] / m[i][i]; r2 -= c[i] * s->b[i]; }
      if (r2 < 0) r2 = 0;
      out[0] = (float)c[0]; out[1] = (float)c[1]; out[2] = (float)c[2]; out[3] = (float)sqrt(c[3] * c[3] + c[4] * c[4]); out[4] = (float)c[5]; }
    out[5] = (float)sqrt(r2 / n); out[6] = sqrtf(s->err2 / (4 * n)); out[7] = s->peak; out[8] = (float)sqrt(r2 / (s->yy + 1e-12)); out[9] = sqrtf(s->rough / s->raw);
    return 1;
}
