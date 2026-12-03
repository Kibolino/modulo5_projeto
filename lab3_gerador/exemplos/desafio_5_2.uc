// Desafio 5.2: while sem chaves. Para s=1 e n=100: 1 -> 4 -> 16 -> 64 -> 256.
// espera: aceito
// execucao: 1 100 -> 256
{ int s; int n; read(s); read(n);
  while (s <= n) s = s + 3 * s; print(s); }
