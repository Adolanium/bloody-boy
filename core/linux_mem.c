// Linux implementation of the subset of Mem used by the core, not a general Win32 layer.
#define _GNU_SOURCE
#include <fcntl.h>
#include <iconv.h>
#include <limits.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

uint64_t VirtualAlloc(uint64_t at, uint64_t bytes, uint32_t kind, uint32_t protect) {
    if (at || kind != 0x3000 || protect != 4) return 0;
    return (uintptr_t)calloc(1, bytes);
}

int32_t VirtualFree(uint64_t at, uint64_t bytes, uint32_t kind) {
    if (bytes || kind != 0x8000) return 0;
    free((void *)at);
    return 1;
}

uint64_t CreateFileW(const uint16_t *path, uint32_t access, uint32_t share, uint64_t sa,
                     uint32_t disposition, uint32_t flags, uint64_t template_file) {
    (void)share; (void)sa; (void)flags; (void)template_file;
    if (access != 0x80000000 || disposition != 3) return UINT64_MAX;
    char name[PATH_MAX], *out = name, *in = (char *)path;
    size_t n = 0, room = sizeof name;
    while (n < PATH_MAX && path[n]) ++n;
    if (n == PATH_MAX) return UINT64_MAX;
    size_t bytes = (n + 1) * sizeof(*path);
    iconv_t conv = iconv_open("UTF-8", "UTF-16LE");
    if (conv == (iconv_t)-1) return UINT64_MAX;
    size_t result = iconv(conv, &in, &bytes, &out, &room);
    iconv_close(conv);
    if (result == (size_t)-1) return UINT64_MAX;
    return (uint64_t)open(name, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
}

int32_t GetFileSizeEx(uint64_t file, uint64_t *size) {
    struct stat st;
    if (fstat((int)file, &st) || !S_ISREG(st.st_mode)) return 0;
    *size = st.st_size;
    return 1;
}

uint64_t CreateFileMappingW(uint64_t file, uint64_t sa, uint32_t protect,
                            uint32_t high, uint32_t low, uint64_t name) {
    if (sa || protect != 2 || high || low || name) return 0;
    // Mapping and file handles close independently. Zero means mapping failed.
    int fd = fcntl((int)file, F_DUPFD_CLOEXEC, 3);
    return fd < 0 ? 0 : (uint64_t)fd;
}

int32_t CloseHandle(uint64_t handle) { return close((int)handle) == 0; }

// The loader passes only the address back on unmap. Keep lengths for both
// long-lived cartridge mappings and the overlapping save-detection windows.
struct view { void *base; size_t len; struct view *next; };
static struct view *views;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

uint64_t MapViewOfFile(uint64_t fd, uint32_t access, uint32_t high, uint32_t low, uint64_t len) {
    uint64_t size;
    if (access != 4 || high || !GetFileSizeEx(fd, &size) || low > size || len > size - low) return 0;
    struct view *v = malloc(sizeof *v);
    if (!v) return 0;
    v->base = mmap(NULL, len, PROT_READ, MAP_PRIVATE, (int)fd, low);
    if (v->base == MAP_FAILED) { free(v); return 0; }
    v->len = len;
    pthread_mutex_lock(&lock);
    v->next = views;
    views = v;
    pthread_mutex_unlock(&lock);
    return (uintptr_t)v->base;
}

int32_t UnmapViewOfFile(uint64_t address) {
    pthread_mutex_lock(&lock);
    struct view **p = &views;
    while (*p && (*p)->base != (void *)address) p = &(*p)->next;
    struct view *v = *p;
    if (v) *p = v->next;
    pthread_mutex_unlock(&lock);
    if (!v) return 0;
    int ok = munmap(v->base, v->len) == 0;
    free(v);
    return ok;
}

void GetLocalTime(uint64_t dst) {
    struct timespec ts = {0};
    struct tm t = {0};
    clock_gettime(CLOCK_REALTIME, &ts);
    localtime_r(&ts.tv_sec, &t);
    uint16_t fields[] = {t.tm_year + 1900, t.tm_mon + 1, t.tm_wday, t.tm_mday,
                         t.tm_hour, t.tm_min, t.tm_sec, ts.tv_nsec / 1000000};
    memcpy((void *)dst, fields, sizeof fields);
}

void GetSystemTimeAsFileTime(uint64_t dst) {
    struct timespec ts = {0};
    clock_gettime(CLOCK_REALTIME, &ts);
    uint64_t ticks = (ts.tv_sec + 11644473600ULL) * 10000000 + ts.tv_nsec / 100;
    memcpy((void *)dst, &ticks, sizeof ticks);
}
