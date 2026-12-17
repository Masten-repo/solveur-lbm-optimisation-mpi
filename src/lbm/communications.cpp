#include <lbm/communications.hpp>
#include <lbm/physics.hpp>

#include <cassert>
#include <climits>
#include <cmath>
#include <numeric>

/// @brief Saves the result of one step of computation.
///
/// This function can be called multiple times when a MPI save on multiple
/// processes happens (e.g. saving them one at a time on each domain).
/// Writes only velocities and macroscopic densities in the form of single
/// precision floating-point numbers.
///
/// @param fp File descriptor to write to.
/// @param mesh Domain to save.
void save_frame(FILE* fp, const Mesh* mesh) {
  lbm_file_entry_t buffer[WRITE_BUFFER_ENTRIES];
  size_t cnt = 0;
  for (size_t i = 1; i < mesh->width - 1; i++) {
    for (size_t j = 1; j < mesh->height - 1; j++) {
      const double density = get_cell_density(mesh, i, j);
      Vector v;
      get_cell_velocity(v, mesh, i, j, density);
      const double norm = std::sqrt(get_vect_norm_2(v, v));

      buffer[cnt].rho = density;
      buffer[cnt].v   = norm;
      cnt++;
      assert(cnt <= WRITE_BUFFER_ENTRIES);
      if (cnt == WRITE_BUFFER_ENTRIES) {
        if (fwrite(buffer, sizeof(*buffer), cnt, fp) != cnt) fatal("Cannot write frame");
        cnt = 0;
      }
    }
  }
  if (cnt != 0) {
    if (fwrite(buffer, sizeof(*buffer), cnt, fp) != cnt) fatal("Cannot write frame");
  }
}

void save_frame_all_domain(FILE* fp, Mesh* source_mesh, Mesh* temp) {
  int comm_size, rank;
  MPI_Comm_size(MPI_COMM_WORLD, &comm_size);
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);

  // If we have more than one process
  if (1 < comm_size) {
    if (rank == RANK_MASTER) {
      // Rank 0 renders its local Mesh
      save_frame(fp, source_mesh);
      // Rank 0 receives & render other processes meshes
      for (int i = 1; i < comm_size; ++i) {
        MPI_Status status;
        MPI_Recv(
          temp->cells,
          source_mesh->width * source_mesh->height * DIRECTIONS,
          MPI_DOUBLE,
          i,
          0,
          MPI_COMM_WORLD,
          &status
        );
        save_frame(fp, temp);
      }
    } else {
      // All other ranks send their local mesh
      MPI_Send(
        source_mesh->cells,
        source_mesh->width * source_mesh->height * DIRECTIONS,
        MPI_DOUBLE,
        RANK_MASTER,
        0,
        MPI_COMM_WORLD
      );
    }
  } else {
    // Only 0 renders its local mesh
    save_frame(fp, source_mesh);
  }
}

void lbm_comm_init(lbm_comm_t* c, int rank, int size, uint32_t width, uint32_t height) {
  // Prefer complete rows. Any remaining factors must divide the width.
  c->nb_y = std::gcd(size, static_cast<int>(height));
  c->nb_x = size / c->nb_y;
  if (width % c->nb_x != 0) {
    if (rank == 0) fprintf(stderr, "Cannot divide %u x %u into %d equal tiles.\n", width, height, size);
    MPI_Abort(MPI_COMM_WORLD, 1);
  }
  const int ix = rank % c->nb_x;
  const int iy = rank / c->nb_x;
  c->width = width / c->nb_x + 2;
  c->height = height / c->nb_y + 2;
  c->x = ix * (c->width - 2);
  c->y = iy * (c->height - 2);
  c->left_id   = ix == 0           ? MPI_PROC_NULL : rank - 1;
  c->right_id  = ix == c->nb_x - 1 ? MPI_PROC_NULL : rank + 1;
  c->top_id    = iy == 0           ? MPI_PROC_NULL : rank - c->nb_x;
  c->bottom_id = iy == c->nb_y - 1 ? MPI_PROC_NULL : rank + c->nb_x;

  const uint64_t plane = uint64_t(c->width) * c->height;
  if (plane > INT_MAX / DIRECTIONS) {
    if (rank == 0) fprintf(stderr, "Local mesh exceeds MPI count limit.\n");
    MPI_Abort(MPI_COMM_WORLD, 1);
  }
  if (c->nb_x > 1) {
    // One column (without corners) in each of the nine SoA planes.
    MPI_Datatype strip;
    MPI_Type_vector(c->height - 2, 1, c->width, MPI_DOUBLE, &strip);
    MPI_Type_create_hvector(DIRECTIONS, 1, plane * sizeof(double), strip, &c->column);
    MPI_Type_commit(&c->column);
    MPI_Type_free(&strip);
  }
  if (c->nb_y > 1) {
    MPI_Type_vector(DIRECTIONS, c->width, plane, MPI_DOUBLE, &c->row);
    MPI_Type_commit(&c->row);
  }
  if (rank == 0) printf("MPI tiles: %d x %d\n", c->nb_x, c->nb_y);
}

void lbm_comm_release(lbm_comm_t* c) {
  if (c->column != MPI_DATATYPE_NULL) MPI_Type_free(&c->column);
  if (c->row != MPI_DATATYPE_NULL) MPI_Type_free(&c->row);
}

void lbm_comm_halo_exchange(const lbm_comm_t* c, Mesh* m) {
  const int right = m->width - 2, bottom = m->height - 2;
  auto at = [m](int x, int y) { return &Mesh_get_cell(m, x, y, 0); };
  if (c->nb_x > 1) {
    MPI_Sendrecv(at(right, 1), 1, c->column, c->right_id, 1,
                 at(0, 1), 1, c->column, c->left_id, 1, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    MPI_Sendrecv(at(1, 1), 1, c->column, c->left_id, 2,
                 at(right + 1, 1), 1, c->column, c->right_id, 2, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
  }
  if (c->nb_y > 1) {
    // The full rows now also carry the diagonal neighbours from the x exchange.
    // MPI_PROC_NULL leaves the physical ghosts at their prescribed values.
    MPI_Sendrecv(at(0, bottom), 1, c->row, c->bottom_id, 3,
                 at(0, 0), 1, c->row, c->top_id, 3, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    MPI_Sendrecv(at(0, 1), 1, c->row, c->top_id, 4,
                 at(0, bottom + 1), 1, c->row, c->bottom_id, 4, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
  }
}
