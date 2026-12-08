// MDC de Euclides por subtrações: o programa que o roteiro do vídeo digita ao vivo.
// entrada: 84 36
// saida: 12
{
  int a; int b;
  read(a); read(b);
  while (a != b) {
    if (a > b) a = a - b;
    else b = b - a;
  }
  print(a);
}
