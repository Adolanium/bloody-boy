// Translate the link cable's WinSock conventions without overriding libc symbols.
#define _GNU_SOURCE
#include <errno.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <stdint.h>
#include <sys/socket.h>
#include <unistd.h>

int32_t WSAStartup(uint16_t version, uint64_t data) {
    // POSIX sockets need no process-wide initialization or WSADATA buffer.
    (void)data;
    return version == 0x0202 ? 0 : -1;
}
int32_t WSACleanup(void) { return 0; }
int32_t closesocket(uint64_t fd) { return close((int)fd); }
int32_t WSAGetLastError(void) {
    if (errno == EAGAIN || errno == EINPROGRESS || errno == EALREADY || errno == EINTR) return 10035;
    if (errno == EISCONN) return 10056;
    return errno;
}

static uint64_t configure(int fd, int listener) {
    if (fd < 0) return UINT64_MAX;
    int one = 1;
    if (setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one) ||
        (listener && setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one))) {
        close(fd);
        return UINT64_MAX;
    }
    return (uint64_t)fd;
}

uint64_t bba_socket(int32_t listener) {
    return configure(socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0), listener);
}
uint64_t bba_accept(uint64_t fd) {
    return configure(accept4((int)fd, NULL, NULL, SOCK_NONBLOCK | SOCK_CLOEXEC), 0);
}
int32_t bba_bind(uint64_t fd, uint64_t addr) {
    return bind((int)fd, (const struct sockaddr *)addr, sizeof(struct sockaddr_in));
}
int32_t bba_listen(uint64_t fd) { return listen((int)fd, 3); }
int32_t bba_connect(uint64_t fd, uint64_t addr) {
    return connect((int)fd, (const struct sockaddr *)addr, sizeof(struct sockaddr_in));
}
int32_t bba_send(uint64_t fd, uint64_t buf, int32_t len) {
    return (int32_t)send((int)fd, (void *)buf, len, MSG_NOSIGNAL);
}
int32_t bba_recv(uint64_t fd, uint64_t buf, int32_t len) {
    return (int32_t)recv((int)fd, (void *)buf, len, 0);
}
