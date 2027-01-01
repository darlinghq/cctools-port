/*
 * The corecrypto and CommonDigest calls that ld64 makes, over the bundled
 * sha1.c and sha256.c.
 */
#ifndef COMPAT_CORECRYPTO_H
#define COMPAT_CORECRYPTO_H

#include <stddef.h>
#include <stdint.h>

#include "sha1.h"
#include "sha256.h"

#define CCSHA1_OUTPUT_SIZE   SHA1_DIGEST_SIZE
#define CCSHA256_OUTPUT_SIZE SHA256_DIGEST_SIZE

typedef union {
	SHA1_CTX sha1;
	SHA256_CTX sha256;
} cc_digest_ctx;

struct ccdigest_info {
	unsigned int output_size;
	void (*init)(cc_digest_ctx* ctx);
	void (*update)(cc_digest_ctx* ctx, size_t len, const void* data);
	void (*final)(cc_digest_ctx* ctx, unsigned char* digest);
};

static inline void cc_sha1_init(cc_digest_ctx* ctx) { SHA1_Init(&ctx->sha1); }
static inline void cc_sha1_update(cc_digest_ctx* ctx, size_t len, const void* data) {
	SHA1_Update(&ctx->sha1, (const uint8_t*)data, len);
}
static inline void cc_sha1_final(cc_digest_ctx* ctx, unsigned char* digest) { SHA1_Final(&ctx->sha1, digest); }

static inline void cc_sha256_init(cc_digest_ctx* ctx) { SHA256_Init(&ctx->sha256); }
static inline void cc_sha256_update(cc_digest_ctx* ctx, size_t len, const void* data) {
	SHA256_Update(&ctx->sha256, (const uint8_t*)data, len);
}
static inline void cc_sha256_final(cc_digest_ctx* ctx, unsigned char* digest) { SHA256_Final(&ctx->sha256, digest); }

static inline const struct ccdigest_info* ccsha1_di(void) {
	static const struct ccdigest_info di = { CCSHA1_OUTPUT_SIZE, cc_sha1_init, cc_sha1_update, cc_sha1_final };
	return &di;
}

static inline const struct ccdigest_info* ccsha256_di(void) {
	static const struct ccdigest_info di = { CCSHA256_OUTPUT_SIZE, cc_sha256_init, cc_sha256_update, cc_sha256_final };
	return &di;
}

#define ccdigest_di_decl(di, ctx)           cc_digest_ctx ctx
#define ccdigest_init(di, ctx)              ((di)->init(&(ctx)))
#define ccdigest_update(di, ctx, len, data) ((di)->update(&(ctx), (len), (data)))
#define ccdigest_final(di, ctx, digest)     ((di)->final(&(ctx), (digest)))

#define kCCDigestSHA256 1

static inline int CCDigest(int algorithm, const void* data, size_t length, unsigned char* digest) {
	if (algorithm != kCCDigestSHA256)
		return -1;
	cc_digest_ctx ctx;
	cc_sha256_init(&ctx);
	cc_sha256_update(&ctx, length, data);
	cc_sha256_final(&ctx, digest);
	return 0;
}

#endif
