// Cadeia de else if: tres ramos, cada um com o seu backpatch.
// espera: aceito
// execucao: -3 -> -1
// execucao: 0 -> 0
// execucao: 8 -> 1
{ int a; read(a);
  if (a < 0) print(-1);
  else if (a == 0) print(0);
  else print(1); }
