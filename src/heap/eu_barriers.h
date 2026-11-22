#ifndef EU_BARRIERS_H
#define EU_BARRIERS_H
#include "acww.h"
#define BARRIER_FIRST 0x0C00
#define BARRIER_PATTERNS 64
#define BARRIER_COUNT (3*2*BARRIER_PATTERNS)
#define BARRIER_LIMIT 512
int barrier_is(unsigned);
u16 barrier_code(unsigned,unsigned,unsigned);
unsigned barrier_connections(unsigned,int,int);
int barrier_change(int,int,unsigned);
void barrier_position(int,int);
void barrier_free(void);
int barrier_prepare(void *,unsigned,void **,u32 *);
void barrier_restore(void *,const u32 *);
extern unsigned s_barrier_kind;
#endif
