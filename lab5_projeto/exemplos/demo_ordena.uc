// Ordenação por bolha: lê 5 números e os imprime em ordem crescente.
// Arranjo, três laços while aninhados, if e troca de valores.
// entrada: 5 3 9 1 4
// saida: 1 3 4 5 9
{
  int[5] v; int i; int j; int t; int n;
  n = 5;
  i = 0;
  while (i < n) { read(v[i]); i = i + 1; }
  i = 0;
  while (i < n - 1) {
    j = 0;
    while (j < n - 1 - i) {
      if (v[j] > v[j + 1]) {
        t = v[j]; v[j] = v[j + 1]; v[j + 1] = t;
      }
      j = j + 1;
    }
    i = i + 1;
  }
  i = 0;
  while (i < n) { print(v[i]); i = i + 1; }
}
