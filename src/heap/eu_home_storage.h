#ifndef EU_HOME_STORAGE_H
#define EU_HOME_STORAGE_H
#include "acww.h"
#define HS_ITEMS 2000
#define HS_FIRST 0x40000u
#define HS_STRIDE 0x5000u
#define HS_DATA 0x800u
typedef struct { u32 owner[4], hash[4]; } HomeStorageMeta;
HomeStorageMeta *home_storage_meta(void);
int home_storage_slot(void);
int home_storage_open(void);
int home_storage_is_home(void);
unsigned home_storage_capacity(unsigned);
int home_storage_deposit(u16 *, unsigned);
int home_storage_withdraw(unsigned, u16 *);
int home_storage_snapshot(int);
void home_storage_reset(void);
int home_wardrobe_apply(const u16 *,u16 *,unsigned);
u16 *home_storage_items(void);
void home_storage_changed(void);
#endif
