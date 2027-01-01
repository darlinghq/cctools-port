project(as)


if(CMAKE_HOST_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
	add_compile_definitions(__arm64__)
endif()

# i386 has a different CPU type/subtype, but Darling only supports x86_64
include(${CMAKE_CURRENT_SOURCE_DIR}/../emulated_host.cmake)
if (NOT CCTOOLS_EMULATED_HOST_ARM)
	add_compile_definitions(
		EMULATED_HOST_CPU_TYPE=16777223
		EMULATED_HOST_CPU_SUBTYPE=3
	)
else ()
	add_compile_definitions(
		EMULATED_HOST_CPU_TYPE=16777228
		EMULATED_HOST_CPU_SUBTYPE=0
	)
endif()

add_compile_definitions(
	NeXT_MOD
	__DARWIN_UNIX03
	__LITTLE_ENDIAN__
	PROGRAM_PREFIX="${APPLE_TARGET_TRIPLET_PRIMARY}-"
	PACKAGE_NAME="cctools-darling"
	PACKAGE_VERSION="1035.1.102"
	__STDC_LIMIT_MACROS=1
	__STDC_CONSTANT_MACROS=1
	STDC_HEADERS=1
	HAVE_SYS_TYPES_H=1
	HAVE_SYS_STAT_H=1
	HAVE_STDLIB_H=1
	HAVE_STRING_H=1
	HAVE_MEMORY_H=1
	HAVE_STRINGS_H=1
	HAVE_INTTYPES_H=1
	HAVE_STDINT_H=1
	HAVE_UNISTD_H=1
	HAVE_DLFCN_H=1

	HAVE_BCMP=1
	HAVE_BZERO=1
	HAVE_BCOPY=1
	HAVE_INDEX=1
	HAVE_RINDEX=1

	u_short=uint16_t
	u_int=uint32_t
)

add_definitions(
	-U__APPLE__
	-U_DARWIN_C_SOURCE
	-U_POSIX_C_SOURCE
)

remove_definitions()

if (NOT CCTOOLS_EMULATED_HOST_ARM)
	add_compile_definitions(
		I386
		i486
		i586
		i686
		ARCH64
	)
else ()
	add_compile_definitions(ARM)
endif()

include_directories(AFTER
	${CMAKE_CURRENT_SOURCE_DIR}/../include
	${CMAKE_CURRENT_SOURCE_DIR}/../include/foreign
	${CMAKE_CURRENT_SOURCE_DIR}/../libstuff
	${CMAKE_CURRENT_SOURCE_DIR}
)

set(AS_SOURCES
	app.c
	as.c
	atof-generic.c
	atof-ieee.c
	expr.c
	fixes.c 
	flonum-const.c
	flonum-copy.c
	flonum-mult.c
	frags.c
	hash.c
	hex-value.c
	input-file.c
	input-scrub.c
	layout.c
	messages.c
	obstack.c
	read.c
	sections.c
	symbols.c
	write_object.c
	xmalloc.c
	dwarf2dbg.c

	../libstuff/apple_version.c
	../libstuff/arch.c
	../libstuff/rnd.c
	../libstuff/port.c
	../libstuff/write64.c
	../libstuff/bytesex.c
	../libstuff/best_arch.c
	../libstuff/allocate.c
	../libstuff/fatals.c
	../libstuff/diagnostics.c
)

if (NOT CCTOOLS_EMULATED_HOST_ARM)
	list(APPEND AS_SOURCES i386.c)
else ()
	list(APPEND AS_SOURCES arm.c)
endif()

add_executable(${APPLE_TARGET_TRIPLET_PRIMARY}-as ${AS_SOURCES})
