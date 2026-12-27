import 'package:flutter_test/flutter_test.dart';

List<List<String>> parseFullCsv(String content) {
  String text = content;
  if (text.startsWith('\uFEFF')) {
    text = text.substring(1); // Strip UTF-8 BOM
  }
  final rows = <List<String>>[];
  final currentRow = <String>[];
  final currentField = StringBuffer();
  bool inQuotes = false;

  for (int i = 0; i < text.length; i++) {
    final char = text[i];

    if (char == '"') {
      if (inQuotes && i + 1 < text.length && text[i + 1] == '"') {
        currentField.write('"');
        i++; // Skip escaped quote
      } else {
        inQuotes = !inQuotes;
      }
    } else if (char == ',' && !inQuotes) {
      currentRow.add(currentField.toString().trim());
      currentField.clear();
    } else if ((char == '\n' ||
            (char == '\r' && (i + 1 == text.length || text[i + 1] != '\n'))) &&
        !inQuotes) {
      currentRow.add(currentField.toString().trim());
      currentField.clear();
      if (currentRow.any((f) => f.isNotEmpty)) {
        rows.add(List.from(currentRow));
      }
      currentRow.clear();
    } else if (char == '\r' &&
        !inQuotes &&
        i + 1 < text.length &&
        text[i + 1] == '\n') {
      // CRLF newline
      currentRow.add(currentField.toString().trim());
      currentField.clear();
      if (currentRow.any((f) => f.isNotEmpty)) {
        rows.add(List.from(currentRow));
      }
      currentRow.clear();
      i++; // Skip \n
    } else {
      currentField.write(char);
    }
  }

  if (currentField.isNotEmpty || currentRow.isNotEmpty) {
    currentRow.add(currentField.toString().trim());
    if (currentRow.any((f) => f.isNotEmpty)) {
      rows.add(List.from(currentRow));
    }
  }

  return rows;
}

void main() {
  group('CSV Hardened Parser Tests', () {
    test('Handles UTF-8 BOM correctly', () {
      const input = '\uFEFFTitle,Price\nSofa,250';
      final rows = parseFullCsv(input);
      expect(rows.length, 2);
      expect(rows[0], ['Title', 'Price']);
      expect(rows[1], ['Sofa', '250']);
    });

    test('Handles both LF and CRLF newlines', () {
      const crlfInput = 'Title,Price\r\nPhone,500\r\nLaptop,1200\r\n';
      final rows = parseFullCsv(crlfInput);
      expect(rows.length, 3);
      expect(rows[1], ['Phone', '500']);
      expect(rows[2], ['Laptop', '1200']);
    });

    test('Handles commas inside quoted fields', () {
      const input =
          'Title,Description,Price\n"Dining Table, 6 Chairs","Beautiful, sturdy wood",350';
      final rows = parseFullCsv(input);
      expect(rows.length, 2);
      expect(rows[1][0], 'Dining Table, 6 Chairs');
      expect(rows[1][1], 'Beautiful, sturdy wood');
      expect(rows[1][2], '350');
    });

    test('Handles escaped double quotes inside quoted fields', () {
      const input =
          'Title,Description\n"Special ""Vintage"" Watch","Collector\'s item"';
      final rows = parseFullCsv(input);
      expect(rows.length, 2);
      expect(rows[1][0], 'Special "Vintage" Watch');
    });

    test('Handles multiline quoted descriptions', () {
      const input =
          'Title,Description,Price\n"Bed Frame","Line 1\nLine 2\nLine 3",150';
      final rows = parseFullCsv(input);
      expect(rows.length, 2);
      expect(rows[1][0], 'Bed Frame');
      expect(rows[1][1], 'Line 1\nLine 2\nLine 3');
      expect(rows[1][2], '150');
    });

    test('Handles full Unicode characters (Urdu, Arabic, Emojis, Cyrillic)', () {
      const input =
          'Title,Price\n"کار برائے فروخت 🚗",15000\n"Квартира в центре",45000';
      final rows = parseFullCsv(input);
      expect(rows.length, 3);
      expect(rows[1][0], 'کار برائے فروخت 🚗');
      expect(rows[2][0], 'Квартира в центре');
    });

    test('Gracefully ignores blank and empty lines', () {
      const input = '\n\nTitle,Price\n\nItem 1,100\n\n\nItem 2,200\n\n';
      final rows = parseFullCsv(input);
      expect(rows.length, 3);
      expect(rows[0], ['Title', 'Price']);
      expect(rows[1], ['Item 1', '100']);
      expect(rows[2], ['Item 2', '200']);
    });

    test('High-volume performance test with 1,500 rows', () {
      final buffer = StringBuffer('Title,Price,Description\n');
      for (int i = 1; i <= 1500; i++) {
        buffer.write(
          '"Product Number $i",$i,"Detailed description for item $i with, commas and ""quotes"""\n',
        );
      }
      final stopwatch = Stopwatch()..start();
      final rows = parseFullCsv(buffer.toString());
      stopwatch.stop();

      expect(rows.length, 1501);
      expect(rows.last[0], 'Product Number 1500');
      expect(
        stopwatch.elapsedMilliseconds,
        lessThan(500),
      ); // Must parse 1500 rows in < 500ms
    });
  });
}
