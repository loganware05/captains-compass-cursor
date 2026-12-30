#include "Bridge.h"
#include <Security/Security.h>
#include <sys/sysctl.h>
#include <libproc.h>
#include <unistd.h>
#include <string.h>

static uint64_t birth(int pid) {
    struct kinfo_proc k = {0};
    size_t n = sizeof k;
    int mib[] = {CTL_KERN, KERN_PROC, KERN_PROC_PID, pid};
    if (pid <= 0 || sysctl(mib, 4, &k, &n, NULL, 0) || n != sizeof k ||
        k.kp_eproc.e_ucred.cr_uid != getuid() || k.kp_proc.p_pid != pid ||
        k.kp_proc.p_starttime.tv_sec <= 0) return 0;
#ifndef TEXTEDIT_GUIDE
    if (k.kp_eproc.e_ppid != getpid()) return 0;
#endif
    return (uint64_t)k.kp_proc.p_starttime.tv_sec * 1000000 + k.kp_proc.p_starttime.tv_usec;
}

// The pilot requires its child. The separate Guide build admits only system TextEdit.
uint64_t verified_birth(int pid, const char *path, const char *requirement) {
    if (!path || !requirement) return 0;
#ifdef TEXTEDIT_GUIDE
    if (strcmp(path, "/System/Applications/TextEdit.app/Contents/MacOS/TextEdit") ||
        strcmp(requirement, "anchor apple and identifier \"com.apple.TextEdit\"")) return 0;
#endif
    uint64_t start = birth(pid);
    char buf[PROC_PIDPATHINFO_MAXSIZE] = {0};
    if (!start || proc_pidpath(pid,buf,sizeof buf)<=0 || strcmp(path,buf)) return 0;
    SecCodeRef code = NULL;
    SecRequirementRef req = NULL;
    CFNumberRef number = CFNumberCreate(NULL,kCFNumberIntType,&pid);
    if (!number) return 0;
    const void *key = kSecGuestAttributePid, *value = number;
    CFDictionaryRef attributes = CFDictionaryCreate(NULL,&key,&value,1,
        &kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
    CFStringRef text = CFStringCreateWithCString(NULL,requirement,kCFStringEncodingUTF8);
    bool ok = attributes && text &&
        SecCodeCopyGuestWithAttributes(NULL,attributes,0,&code)==errSecSuccess && code &&
        SecRequirementCreateWithString(text,0,&req)==errSecSuccess && req &&
        SecCodeCheckValidity(code,kSecCSStrictValidate,req)==errSecSuccess;
    if (req) CFRelease(req);
    if (code) CFRelease(code);
    if (text) CFRelease(text);
    if (attributes) CFRelease(attributes);
    if (number) CFRelease(number);
    return ok && start == birth(pid) ? start : 0;
}
