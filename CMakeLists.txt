cmake_minimum_required(VERSION 3.25...4.2)

project(
  top.lbm
  LANGUAGES CXX
  VERSION 0.1.0
  DESCRIPTION "Hybrid MPI+OpenMP parallel D2Q9 lattice Boltzmann solver for Kármán vortex street flow"
  HOMEPAGE_URL "https://dssgabriel.github.io/CHP203-TOP/project"
)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
find_package(MPI 3.0 REQUIRED)
find_package(OpenMP 4.0 REQUIRED)

add_library(top.lbm-lib SHARED)
add_executable(top.lbm-exe)
add_executable(top.display)

add_subdirectory(src/lbm)
add_subdirectory(src/bin)

include(CTest)
if(BUILD_TESTING)
  add_executable(test-halos tests/test_halos.cpp)
  target_link_libraries(test-halos PRIVATE top::lbm-lib MPI::MPI_CXX OpenMP::OpenMP_CXX)
  add_test(NAME halos-d2q9 COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 4
    ${MPIEXEC_PREFLAGS} $<TARGET_FILE:test-halos> ${MPIEXEC_POSTFLAGS})
  set_tests_properties(halos-d2q9 PROPERTIES TIMEOUT 30
    ENVIRONMENT "OMP_NUM_THREADS=2;OMPI_MCA_rmaps_base_oversubscribe=1")
  find_package(Python3 COMPONENTS Interpreter)
  if(Python3_Interpreter_FOUND)
    add_test(NAME lbm-mpi COMMAND ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/tests/test_mpi.py)
    set_tests_properties(lbm-mpi PROPERTIES
      ENVIRONMENT "LBM_BUILD=${CMAKE_BINARY_DIR};MPIEXEC=${MPIEXEC_EXECUTABLE}" TIMEOUT 150)
  endif()
endif()
