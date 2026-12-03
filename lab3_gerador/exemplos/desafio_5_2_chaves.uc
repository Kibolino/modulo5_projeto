// Desafio 5.2: o mesmo laco com chaves (um bloco sem declaracoes).
// espera: aceito
// execucao: 1 100 -> 256
{ int s; int n; read(s); read(n);
  while (s <= n) { s = s + 3 * s; } print(s); }
