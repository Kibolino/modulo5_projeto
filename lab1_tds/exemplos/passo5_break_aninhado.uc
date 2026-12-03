{
  int i; int j;
  i = 1;
  while (i <= 3) {
    j = 1;
    while (true) {
      if (j > i) break;
      print(i * 10 + j);
      j = j + 1;
    }
    i = i + 1;
  }
  print(0);
}
