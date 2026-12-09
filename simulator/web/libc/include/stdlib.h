#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void *malloc(size_t n);
void free(void *p);
long strtol(const char *s, char **e, int base);
unsigned long strtoul(const char *s, char **e, int base);
float strtof(const char *s, char **e);
int atoi(const char *s);
int abs(int x);
long labs(long x);
int setenv(const char *n, const char *v, int o);
#ifdef __cplusplus
}
#endif
