/*
 * Serial stand-in for the parts of libdispatch that ld64 uses, so that building
 * the linker needs no libdispatch package. Each block runs at once on the
 * calling thread, which is valid because ld64 never has one block wait for a
 * later one. Links are slower than with libdispatch.
 */
#ifndef CCTOOLS_DISPATCH_SERIAL_H
#define CCTOOLS_DISPATCH_SERIAL_H

#include <stddef.h>

typedef struct dispatch_queue_s* dispatch_queue_t;
typedef dispatch_queue_t dispatch_queue_global_t;
typedef struct dispatch_group_s* dispatch_group_t;
typedef long dispatch_once_t;

#define DISPATCH_APPLY_AUTO ((dispatch_queue_t)0)
#define DISPATCH_QUEUE_SERIAL 0
#define DISPATCH_QUEUE_PRIORITY_HIGH 2
#define DISPATCH_TIME_FOREVER (~0ull)

static inline void dispatch_apply(size_t iterations, dispatch_queue_t queue, void (^block)(size_t)) {
	(void)queue;
	for (size_t i = 0; i < iterations; ++i)
		block(i);
}

static inline dispatch_queue_global_t dispatch_get_global_queue(long priority, unsigned long flags) {
	(void)priority;
	(void)flags;
	return 0;
}

static inline dispatch_queue_t dispatch_queue_create(const char* label, int attr) {
	(void)label;
	(void)attr;
	return 0;
}

static inline void dispatch_sync(dispatch_queue_t queue, void (^block)(void)) {
	(void)queue;
	block();
}

static inline dispatch_group_t dispatch_group_create(void) {
	return 0;
}

static inline void dispatch_group_async(dispatch_group_t group, dispatch_queue_t queue, void (^block)(void)) {
	(void)group;
	(void)queue;
	block();
}

static inline long dispatch_group_wait(dispatch_group_t group, unsigned long long timeout) {
	(void)group;
	(void)timeout;
	return 0;
}

static inline void dispatch_release(void* object) {
	(void)object;
}

static inline void dispatch_once(dispatch_once_t* predicate, void (^block)(void)) {
	if (!*predicate) {
		*predicate = 1;
		block();
	}
}

#endif
