#include "Lab.h"
#include <Security/Security.h>
#include <libproc.h>
#include <sys/sysctl.h>
#include <sys/wait.h>
#include <spawn.h>
#include <unistd.h>
#include <string.h>
#include <errno.h>

uint64_t lab_parent(const char *path, const char *requirement) {
    pid_t pid = getppid();
    char buf[PROC_PIDPATHINFO_MAXSIZE] = {0};
    struct kinfo_proc k = {0};
    int mib[] = {CTL_KERN, KERN_PROC, KERN_PROC_PID, pid};
    size_t len = sizeof(k);
    if (pid <= 1 || sysctl(mib,4,&k,&len,NULL,0) || len != sizeof(k) ||
        k.kp_eproc.e_ucred.cr_uid != getuid() || k.kp_proc.p_pid != pid ||
        proc_pidpath(pid,buf,sizeof(buf)) <= 0 || strcmp(buf,path)) return 0;
    SecCodeRef parent = NULL;
    SecRequirementRef req = NULL;
    CFNumberRef number = CFNumberCreate(NULL,kCFNumberIntType,&pid);
    CFStringRef rule = CFStringCreateWithCString(NULL,requirement,kCFStringEncodingUTF8);
    const void *key = kSecGuestAttributePid, *value = number;
    CFDictionaryRef attrs = number ? CFDictionaryCreate(NULL,&key,&value,1,
        &kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks) : NULL;
    int ok = attrs && rule &&
        SecCodeCopyGuestWithAttributes(NULL,attrs,0,&parent)==0 &&
        SecRequirementCreateWithString(rule,0,&req)==0 &&
        SecCodeCheckValidity(parent,kSecCSStrictValidate,req)==0 && getppid()==pid;
    if (parent) CFRelease(parent);
    if (req) CFRelease(req);
    if (attrs) CFRelease(attrs);
    if (number) CFRelease(number);
    if (rule) CFRelease(rule);
    return ok ? (uint64_t)k.kp_proc.p_starttime.tv_sec * 1000000 + k.kp_proc.p_starttime.tv_usec : 0;
}

// Only private pipes and the inherited diagnostic error stream. The sole waiter owns the child until reaped.
int lab_spawn(const char *path, int *input, int *output) {
    int a[2], b[2];
    if (pipe(a)) return -1;
    if (pipe(b)) { close(a[0]); close(a[1]); return -1; }
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attr;
    pid_t pid = -1;
    if (posix_spawn_file_actions_init(&actions)) goto done;
    if (posix_spawnattr_init(&attr)) goto free_actions;
    char *argv[] = {(char *)path, NULL}, *env[] = {NULL};
    if (posix_spawnattr_setflags(&attr, POSIX_SPAWN_CLOEXEC_DEFAULT) ||
        posix_spawn_file_actions_adddup2(&actions,a[0],0) ||
        posix_spawn_file_actions_adddup2(&actions,b[1],1) ||
        posix_spawn_file_actions_addinherit_np(&actions,2) ||
        posix_spawn(&pid,path,&actions,&attr,argv,env)) pid = -1;
    posix_spawnattr_destroy(&attr);
free_actions:
    posix_spawn_file_actions_destroy(&actions);
done:
    close(a[0]); close(b[1]);
    if (pid <= 1) { close(a[1]); close(b[0]); return -1; }
    *input = a[1]; *output = b[0];
    return pid;
}

// 0 = clean, 1 = abnormal, 2 = still running, -1 = no owned child
int lab_wait(int pid, int milliseconds) {
    if (pid <= 1) return -1;
    for (int i=0; i<=milliseconds; ++i) {
        int status;
        int result = waitpid(pid,&status,WNOHANG);
        if (result == pid) return WIFEXITED(status) && WEXITSTATUS(status)==0 ? 0 : 1;
        if (result < 0 && errno != EINTR) return -1;
        usleep(1000);
    }
    return 2;
}
