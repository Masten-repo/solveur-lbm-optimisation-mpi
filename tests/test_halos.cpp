#include <lbm/lib.hpp>
#include <cstdio>
#include <cstdlib>
#include <mpi.h>

// Each population and global coordinate has a distinct, exact integer code.
// A 2 x 2 cut exercises all four diagonal neighbours and both physical edges.
constexpr int nx = 12, ny = 10;
static double code(int x, int y, int k) {
  return 1 + x + (nx + 2) * (y + (ny + 2) * k);
}

int main(int argc, char** argv) {
  int provided, rank, size;
  MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided);
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);
  MPI_Comm_size(MPI_COMM_WORLD, &size);
  if (provided < MPI_THREAD_FUNNELED || size != 4) {
    MPI_Finalize();
    return EXIT_FAILURE;
  }

  lbm_comm_t tile;
  lbm_comm_init(&tile, rank, size, nx, ny);
  Mesh src{}, dst{};
  Mesh_init(&src, tile.width, tile.height);
  Mesh_init(&dst, tile.width, tile.height);
  const int w = tile.width, h = tile.height;
  for (int y = 0; y < h; ++y) {
    for (int x = 0; x < w; ++x) {
      const int gx = tile.x + x, gy = tile.y + y;
      const bool inside = x > 0 && x < w - 1 && y > 0 && y < h - 1;
      const bool boundary = gx == 0 || gx == nx + 1 || gy == 0 || gy == ny + 1;
      for (int k = 0; k < DIRECTIONS; ++k) {
        Mesh_get_cell(&src, x, y, k) = inside || boundary ? code(gx, gy, k) : -1;
        Mesh_get_cell(&dst, x, y, k) = -2;
      }
    }
  }
  lbm_comm_halo_exchange(&tile, &src);
  propagation(&dst, &src);
  constexpr int dx[] = {0, 1, 0, -1, 0, 1, -1, -1, 1};
  constexpr int dy[] = {0, 0, 1, 0, -1, 1, 1, -1, -1};
  int errors = 0;
  for (int y = 1; y < h - 1; ++y) {
    for (int x = 1; x < w - 1; ++x) {
      for (int k = 0; k < DIRECTIONS; ++k) {
        const double expected = code(tile.x + x - dx[k], tile.y + y - dy[k], k);
        errors += Mesh_get_cell(&dst, x, y, k) != expected;
      }
    }
  }
  int total;
  MPI_Allreduce(&errors, &total, 1, MPI_INT, MPI_SUM, MPI_COMM_WORLD);
  if (rank == 0) printf("D2Q9 streaming errors: %d / %d\n", total, nx * ny * DIRECTIONS);
  Mesh_release(&src);
  Mesh_release(&dst);
  lbm_comm_release(&tile);
  MPI_Finalize();
  return total ? EXIT_FAILURE : EXIT_SUCCESS;
}
