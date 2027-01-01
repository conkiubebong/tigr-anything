import 'dart:async';
import 'package:demo/util.dart' as util;
export "src/model.dart";
part 'sample.g.dart';

// class Hidden { void nope() {} }
const text = '''
void fake() {}
''';
const raw = r'a ${ \';

class Cart<T extends Object> extends Base<T> {
  final List<T> items = [];
  void Function(int)? onChange;
  Cart() : super(0), items2 = {'a': 1} {
    reset();
  }
  Cart.empty() : super(0);

  @override
  Future<void> add<K>(T item, {int count = 1}) async {
    if (count > 0) {
      items.forEach((x) { print("}${x}{ ${'nested'}"); });
    }
    for (var i = 0; i < 3; i++) {}
  }

  int get total => items.length;
  set total(int value) {}
  bool operator ==(Object other) => identical(this, other);
}

enum Color {
  red('r'), green('g');

  const Color(this.code);
  final String code;
  String label() => code.toUpperCase();
}

void main() {
  runApp(Cart());
}
