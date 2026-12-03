{
  bool a; bool b;
  a = true; b = true;
  if (a) if (b) print(1);
  b = false;
  if (a) if (b) print(2);
  print(3);
}
