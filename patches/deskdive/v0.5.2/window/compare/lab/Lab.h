#include "../../Bridge.h"
uint64_t lab_parent(const char *path, const char *requirement);
int lab_spawn(const char *path, int *input, int *output);
int lab_wait(int pid, int milliseconds);
