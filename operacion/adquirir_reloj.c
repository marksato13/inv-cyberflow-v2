#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
/* No allocation, serialization, instrumentation or retry inside acquisition. */
int cf_clock_read(int64_t out[3]) {
    struct timespec a, w, z;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &a)) return -1;
    if (clock_gettime(CLOCK_REALTIME, &w)) return -1;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &z)) return -1;
    out[0] = (int64_t)a.tv_sec * 1000000000 + a.tv_nsec;
    out[1] = (int64_t)w.tv_sec * 1000000000 + w.tv_nsec;
    out[2] = (int64_t)z.tv_sec * 1000000000 + z.tv_nsec;
    return 0;
}
