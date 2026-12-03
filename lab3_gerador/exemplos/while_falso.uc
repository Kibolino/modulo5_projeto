// A condicao falsa na entrada: o corpo nunca executa.
// espera: aceito
// execucao: -> 9
{ int k; k = 9;
  while (k < 0) k = k + 1;
  print(k); }
