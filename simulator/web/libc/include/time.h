#pragma once
typedef long long time_t;
struct tm { int tm_sec, tm_min, tm_hour, tm_mday, tm_mon, tm_year, tm_wday, tm_yday, tm_isdst; };
#ifdef __cplusplus
extern "C" {
#endif
void tzset(void);
struct tm *localtime_r(const time_t *t, struct tm *out);
#ifdef __cplusplus
}
#endif
