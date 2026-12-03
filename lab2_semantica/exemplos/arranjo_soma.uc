// a[i] = e (ARMI via temp) e leitura com CONT.
// espera: aceito
// saida: 30
{ int[3] v; int i; int s;
  i = 0; s = 0;
  while (i < 3) { v[i] = i * 10; i = i + 1; }
  i = 0;
  while (i < 3) { s = s + v[i]; i = i + 1; }
  print(s); }
