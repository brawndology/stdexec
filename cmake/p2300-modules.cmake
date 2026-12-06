if(NOT TARGET stdexec_mod)
  get_filename_component(_P2300_PKG_DIR "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
  add_library(stdexec_mod STATIC)
  target_sources(stdexec_mod PUBLIC
    FILE_SET CXX_MODULES
    BASE_DIRS "${_P2300_PKG_DIR}/share/stdexec/modules"
    FILES "${_P2300_PKG_DIR}/share/stdexec/modules/stdexec.cppm"
  )
  target_include_directories(stdexec_mod PUBLIC "${_P2300_PKG_DIR}/include")
  target_compile_definitions(stdexec_mod PUBLIC STDEXEC_BUILD_MODULES=1)
  if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    target_compile_options(stdexec_mod PUBLIC $<$<CONFIG:Release,RelWithDebInfo>:-fno-builtin-vprintf>)
  endif()
  cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL target_link_libraries P2300::P2300 INTERFACE stdexec_mod)
endif()
