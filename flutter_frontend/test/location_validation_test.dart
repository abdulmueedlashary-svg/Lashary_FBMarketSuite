import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/item_data_dialog.dart';

void main() {
  group('Location Validation & Parser Tests', () {
    test('Validates clean City, State inputs accurately', () {
      const raw = 'Dallas, TX\nOrlando, Florida\nChicago, IL\nAustin, Texas';
      final res = validateLocations(raw);

      expect(res.total, equals(4));
      expect(res.valid, equals(4));
      expect(res.needState, equals(0));
      expect(res.issues, isEmpty);
    });

    test('Identifies cities missing state specifications', () {
      const raw = 'Dallas\nHouston\nMiami, FL';
      final res = validateLocations(raw);

      expect(res.total, equals(3));
      expect(res.valid, equals(1)); // Miami, FL
      expect(res.needState, equals(2)); // Dallas, Houston
      expect(res.issues.length, equals(2));
      expect(res.issues[0], contains('Dallas'));
      expect(res.issues[1], contains('Houston'));
    });

    test('Identifies unrecognized state tokens', () {
      const raw = 'Toronto, Ontario\nParis, France\nAtlanta, GA';
      final res = validateLocations(raw);

      expect(res.total, equals(3));
      expect(res.valid, equals(1)); // Atlanta, GA
      expect(res.needState, equals(2));
      expect(res.issues[0], contains('unrecognized state'));
    });

    test('parseLocationList eliminates duplicates case-insensitively', () {
      const raw = 'Dallas, TX\ndallas, tx\nDALLAS, TX\nHouston, TX';
      final list = parseLocationList(raw);

      expect(list.length, equals(2));
      expect(list, contains('Dallas, TX'));
      expect(list, contains('Houston, TX'));
    });

    test('Empty or whitespace string returns zero validation metrics cleanly', () {
      final res = validateLocations('   \n\n  ');
      expect(res.total, equals(0));
      expect(res.valid, equals(0));
      expect(res.needState, equals(0));
      expect(res.issues, isEmpty);
    });
  });
}
