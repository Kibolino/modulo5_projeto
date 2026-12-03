// do-while: o unico backpatch e o dos break do corpo.
// espera: aceito
// execucao: -> 1 2 3 40
{ int i; i = 0;
  do { i = i + 1; if (i == 4) break; print(i); } while (true);
  print(i * 10); }
