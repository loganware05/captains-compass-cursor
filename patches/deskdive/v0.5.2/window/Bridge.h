#include <stdint.h>
#include <stddef.h>
uint8_t ns_policy(const char *name);
uint8_t ns_pattern(const uint8_t *pixels, size_t length);
uint64_t verified_birth(int pid, const char *path, const char *requirement);
