// Fatorial com do-while: lê n e imprime n!.
// entrada: 5
// saida: 120
{
  int n; int f;
  read(n);
  f = 1;
  if (n > 1) {
    do {
      f = f * n;
      n = n - 1;
    } while (n > 1);
  }
  print(f);
}
