#pragma once

#include <cstdint>
#include <mpi.h>
#include <lbm/structures.hpp>

#define RANK_MASTER 0

/// Uniform rectangular tiles, rank = ix + nb_x * iy (also the file order).
struct lbm_comm_t {
  uint32_t x, y;           // global offsets, without ghosts
  uint32_t width, height;  // local sizes, including both ghosts
  int nb_x, nb_y;
  int left_id, right_id, top_id, bottom_id;
  MPI_Datatype column = MPI_DATATYPE_NULL;
  MPI_Datatype row = MPI_DATATYPE_NULL;
};

void lbm_comm_init(lbm_comm_t* mesh, int rank, int size, uint32_t width, uint32_t height);
void lbm_comm_release(lbm_comm_t* mesh);
void lbm_comm_halo_exchange(const lbm_comm_t* mesh, Mesh* post_collision);
void save_frame_all_domain(FILE* fp, Mesh* source_mesh, Mesh* temp);
