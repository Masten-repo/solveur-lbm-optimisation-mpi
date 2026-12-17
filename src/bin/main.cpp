#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include <mpi.h>
#include <omp.h>
#include <lbm/lib.hpp>

int main(int argc, char* argv[]) {
  // All MPI calls are made by the main thread, outside OpenMP regions.
  int provided;
  MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided);
  int rank, size;
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);
  MPI_Comm_size(MPI_COMM_WORLD, &size);
  if (provided < MPI_THREAD_FUNNELED || argc != 2) {
    if (rank == RANK_MASTER) {
      fprintf(stderr, "Usage: %s <CONFIG_FILE> (MPI_THREAD_FUNNELED required)\n", argv[0]);
    }
    MPI_Finalize();
    return EXIT_FAILURE;
  }

  load_config(argv[1]);
  if (rank == RANK_MASTER) print_config();
  lbm_comm_t comm;
  lbm_comm_init(&comm, rank, size, MESH_WIDTH, MESH_HEIGHT);

  Mesh mesh{}, temp{}, render{};
  lbm_mesh_type_t type{};
  Mesh_init(&mesh, comm.width, comm.height);
  Mesh_init(&temp, comm.width, comm.height);
  lbm_mesh_type_t_init(&type, comm.width, comm.height);
  setup_init_state(&mesh, &type, &comm);
  setup_init_state(&temp, &type, &comm);

  FILE* fp = nullptr;
  if (RESULT_FILENAME) {
    if (rank == RANK_MASTER) {
      if (size > 1) Mesh_init(&render, comm.width, comm.height);
      fp = fopen(RESULT_FILENAME, "wb");
      if (!fp) {
        perror(RESULT_FILENAME);
        MPI_Abort(MPI_COMM_WORLD, 1);
      }
      lbm_file_header_t header{RESULT_MAGICK, MESH_WIDTH, MESH_HEIGHT, static_cast<uint32_t>(comm.nb_y)};
      if (fwrite(&header, sizeof(header), 1, fp) != 1) MPI_Abort(MPI_COMM_WORLD, 1);
    }
    save_frame_all_domain(fp, &mesh, &render);
    if (fp && fflush(fp) != 0) MPI_Abort(MPI_COMM_WORLD, 1);
  }

  MPI_Barrier(MPI_COMM_WORLD);
  const double start = MPI_Wtime();
  for (uint32_t step = 1; step <= ITERATIONS; ++step) {
    special_cells(&mesh, &type, &comm);
    collision(&temp, &mesh);
    lbm_comm_halo_exchange(&comm, &temp);
    propagation(&mesh, &temp);
    if (RESULT_FILENAME && step % WRITE_STEP_INTERVAL == 0) {
      save_frame_all_domain(fp, &mesh, &render);
    }
  }
  if (fp && fflush(fp) != 0) MPI_Abort(MPI_COMM_WORLD, 1);
  const double local = MPI_Wtime() - start;
  double elapsed;
  MPI_Reduce(&local, &elapsed, 1, MPI_DOUBLE, MPI_MAX, RANK_MASTER, MPI_COMM_WORLD);
  if (rank == RANK_MASTER) {
    if (fp && fclose(fp) != 0) MPI_Abort(MPI_COMM_WORLD, 1);
    const uint64_t cells = uint64_t(MESH_WIDTH) * MESH_HEIGHT;
    const double mlups = double(cells) * ITERATIONS / (elapsed * 1e6);
    printf("ranks=%d threads_max=%d cells=%llu steps=%u output=%s seconds_max=%.9f\n",
           size, omp_get_max_threads(), static_cast<unsigned long long>(cells), ITERATIONS,
           RESULT_FILENAME ? "on" : "off", elapsed);
    fprintf(stderr, "FOM:  %.6f MLUPS\n", mlups);
  }

  lbm_comm_release(&comm);
  Mesh_release(&mesh);
  Mesh_release(&temp);
  Mesh_release(&render);
  lbm_mesh_type_t_release(&type);
  config_cleanup();
  MPI_Finalize();
  return EXIT_SUCCESS;
}
