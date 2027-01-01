project(ld64)

if(CMAKE_HOST_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
    add_compile_definitions(__arm64__)
endif()

add_definitions(-DHAVE_BCMP=1  -DHAVE_BCOPY=1  )

set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Wno-everything -fblocks")

set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fblocks -std=c++20 -Wno-long-long -Wno-import -Wno-format -Wno-deprecated -Wno-unused-variable -Wno-unused-private-field -Wno-unused-function -Wno-invalid-offsetof -Wno-int-conversion -Wno-char-subscripts -Wno-shift-negative-value")

if(CMAKE_CXX_COMPILER_ID STREQUAL "Clang" AND NOT CMAKE_CXX_COMPILER_VERSION VERSION_LESS "18")
	# ld64 relies on the variable length array extension on purpose (stack buffers)
	set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wno-vla-cxx-extension")
endif()

include_directories(${CMAKE_CURRENT_SOURCE_DIR}/../../include)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/../../include/foreign)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/ld)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/ld/parsers)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/ld/passes)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/mach_o)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/3rd)
# serial replacement for libdispatch, ahead of any system copy
include_directories(BEFORE ${CMAKE_CURRENT_SOURCE_DIR}/3rd/dispatch_serial)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/3rd/include)
include_directories(${CMAKE_CURRENT_SOURCE_DIR}/abstraction)
include_directories(${CMAKE_CURRENT_SOURCE_DIR})

add_definitions(-U__APPLE__
	-D__STDC_LIMIT_MACROS=1
	-D__STDC_CONSTANT_MACROS=1
	-D__DARWIN_UNIX03
	-DPROGRAM_PREFIX="${APPLE_TARGET_TRIPLET_PRIMARY}-"
	-DSTDC_HEADERS=1 -DHAVE_SYS_TYPES_H=1 -DHAVE_SYS_STAT_H=1 -DHAVE_STDLIB_H=1 -DHAVE_STRING_H=1 -DHAVE_MEMORY_H=1 -DHAVE_STRINGS_H=1 -DHAVE_INTTYPES_H=1 -DHAVE_STDINT_H=1 -DHAVE_UNISTD_H=1 -DHAVE_DLFCN_H=1
	-Du_short=uint16_t)

if(NOT (ANDROID OR CMAKE_SYSTEM_NAME STREQUAL "Android"))
	include(CheckIncludeFile)
	check_include_file(execinfo.h HAVE_EXECINFO_H)
	if(HAVE_EXECINFO_H)
		add_definitions(-DHAVE_EXECINFO_H=1)
	endif()
endif()

# i386 has a different CPU type/subtype, but Darling only supports x86_64
include(${CMAKE_CURRENT_SOURCE_DIR}/../../emulated_host.cmake)
if (NOT CCTOOLS_EMULATED_HOST_ARM)
	add_definitions(
		-DEMULATED_HOST_CPU_TYPE=16777223
		-DEMULATED_HOST_CPU_SUBTYPE=3
	)
else ()
	add_definitions(
		-DEMULATED_HOST_CPU_TYPE=16777228
		-DEMULATED_HOST_CPU_SUBTYPE=0
	)
endif (NOT CCTOOLS_EMULATED_HOST_ARM)

set(ld64_sources
	./ld/InputFiles.cpp
	./ld/OutputFile.cpp
	./ld/SymbolTable.cpp
	./ld/code-sign-blobs/blob.cpp
	./ld/parsers/lto_file.cpp
	./ld/parsers/opaque_section_file.cpp
	./ld/parsers/macho_relocatable_file.cpp
	./ld/parsers/macho_dylib_file.cpp
	./ld/parsers/textstub_dylib_file.cpp
	ld/parsers/generic_dylib_file.cpp
	./ld/parsers/archive_file.cpp
	./ld/Options.cpp
	./ld/Resolver.cpp
	./ld/ld.cpp
	./ld/Snapshot.cpp
	./ld/passes/branch_island.cpp
	./ld/passes/compact_unwind.cpp
	./ld/passes/code_dedup.cpp
	./ld/passes/got.cpp
	ld/passes/inits.cpp
	ld/passes/thread_starts.cpp
	./ld/passes/tlvp.cpp
	./ld/passes/branch_shim.cpp
	./ld/passes/dtrace_dof.cpp
	./ld/passes/order.cpp
	./ld/passes/dylibs.cpp
	./ld/passes/stubs/stubs.cpp
	./ld/passes/huge.cpp
	./ld/passes/bitcode_bundle.cpp
	./ld/passes/objc.cpp
	ld/passes/objc_constants.cpp
	ld/passes/objc_stubs.cpp
	ld/PlatformSupport.cpp
	ld/FatFile.cpp
	ld/Mangling.cpp
	ld/ResponseFiles.cpp
	ld/libcodedirectory.c
	mach_o/Error.cpp
	mach_o/ExportsTrie.cpp
	3rd/sha1.c
	3rd/sha256.c
	3rd/reallocf.c
	./3rd/md5.c
	./3rd/strlcat.c
	./3rd/helper.c
	./3rd/strlcpy.c
	./3rd/qsort_r.c
	./3rd/eprintf.c
	3rd/mkpath_np.c
	./ld/debugline.c
)

add_executable(${APPLE_TARGET_TRIPLET_PRIMARY}-ld ${ld64_sources})
if(ANDROID OR CMAKE_SYSTEM_NAME STREQUAL "Android")
	target_link_libraries(${APPLE_TARGET_TRIPLET_PRIMARY}-ld -ldl)
else()
	target_link_libraries(${APPLE_TARGET_TRIPLET_PRIMARY}-ld -lpthread -ldl)
endif()

option(USE_SYSTEM_BLOCKSRUNTIME "Use the system BlocksRuntime instead of the bundled copy" OFF)

if(USE_SYSTEM_BLOCKSRUNTIME)
	find_path(BLOCKSRUNTIME_INCLUDE_DIR Block.h PATH_SUFFIXES blocksruntime REQUIRED)
	find_library(BLOCKSRUNTIME_LIBRARY BlocksRuntime REQUIRED)
	target_include_directories(${APPLE_TARGET_TRIPLET_PRIMARY}-ld PRIVATE "${BLOCKSRUNTIME_INCLUDE_DIR}")
	target_link_libraries(${APPLE_TARGET_TRIPLET_PRIMARY}-ld "${BLOCKSRUNTIME_LIBRARY}")
else()
	target_sources(${APPLE_TARGET_TRIPLET_PRIMARY}-ld PRIVATE
		./3rd/BlocksRuntime/runtime.c
		./3rd/BlocksRuntime/data.c
	)
	target_include_directories(${APPLE_TARGET_TRIPLET_PRIMARY}-ld PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/3rd/BlocksRuntime")
endif()

# musl libc systems need libexecinfo
find_library(EXECINFO
	NAMES
		execinfo
	PATHS
		/usr/lib
		/usr/local/lib
		/opt/local/lib
		/sw/lib
)

if(EXECINFO)
	target_link_libraries(${APPLE_TARGET_TRIPLET_PRIMARY}-ld "${EXECINFO}")
endif()

# install(TARGETS) has no RENAME, so install the built file as a program
install(PROGRAMS $<TARGET_FILE:${APPLE_TARGET_TRIPLET_PRIMARY}-ld>
	DESTINATION libexec/darling/Library/Developer/DarlingCLT/usr/bin
	RENAME ld
)
