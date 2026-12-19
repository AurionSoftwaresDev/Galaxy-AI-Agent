import 'package:flutter/material.dart';

import '../../../../state/assistant_controller.dart';
import '../../../../theme/galaxy_theme.dart';

/// Backend-discovered speech recognition language selector.
class SpeechLanguageCard extends StatelessWidget {
  final AssistantController controller;

  const SpeechLanguageCard({super.key, required this.controller});

  static const Map<String, String> _regionByLanguage = {
    'af': 'ZA',
    'am': 'ET',
    'ar': 'SA',
    'as': 'IN',
    'az': 'AZ',
    'ba': 'RU',
    'be': 'BY',
    'bg': 'BG',
    'bn': 'BD',
    'bo': 'CN',
    'br': 'FR',
    'bs': 'BA',
    'ca': 'ES',
    'cs': 'CZ',
    'cy': 'GB',
    'da': 'DK',
    'de': 'DE',
    'el': 'GR',
    'en': 'GB',
    'es': 'ES',
    'et': 'EE',
    'eu': 'ES',
    'fa': 'IR',
    'fi': 'FI',
    'fo': 'FO',
    'fr': 'FR',
    'gl': 'ES',
    'gu': 'IN',
    'ha': 'NG',
    'haw': 'US',
    'he': 'IL',
    'hi': 'IN',
    'hr': 'HR',
    'ht': 'HT',
    'hu': 'HU',
    'hy': 'AM',
    'id': 'ID',
    'is': 'IS',
    'it': 'IT',
    'ja': 'JP',
    'jw': 'ID',
    'ka': 'GE',
    'kk': 'KZ',
    'km': 'KH',
    'kn': 'IN',
    'ko': 'KR',
    'la': 'VA',
    'lb': 'LU',
    'ln': 'CD',
    'lo': 'LA',
    'lt': 'LT',
    'lv': 'LV',
    'mg': 'MG',
    'mi': 'NZ',
    'mk': 'MK',
    'ml': 'IN',
    'mn': 'MN',
    'mr': 'IN',
    'ms': 'MY',
    'mt': 'MT',
    'my': 'MM',
    'ne': 'NP',
    'nl': 'NL',
    'nn': 'NO',
    'no': 'NO',
    'oc': 'FR',
    'pa': 'IN',
    'pl': 'PL',
    'ps': 'AF',
    'pt': 'PT',
    'ro': 'RO',
    'ru': 'RU',
    'sa': 'IN',
    'sd': 'PK',
    'si': 'LK',
    'sk': 'SK',
    'sl': 'SI',
    'sn': 'ZW',
    'so': 'SO',
    'sq': 'AL',
    'sr': 'RS',
    'su': 'ID',
    'sv': 'SE',
    'sw': 'TZ',
    'ta': 'IN',
    'te': 'IN',
    'tg': 'TJ',
    'th': 'TH',
    'tk': 'TM',
    'tl': 'PH',
    'tr': 'TR',
    'tt': 'RU',
    'uk': 'UA',
    'ur': 'PK',
    'uz': 'UZ',
    'vi': 'VN',
    'yi': 'IL',
    'yo': 'NG',
    'yue': 'HK',
    'zh': 'CN',
  };

  static String _flagFor(String code) {
    if (code == 'auto') return '🌐';
    if (code == 'hinglish') return '🇮🇳';
    final region = _regionByLanguage[code];
    if (region == null) return '🌐';
    return String.fromCharCodes(
      region.codeUnits.map((letter) => 0x1F1E6 + letter - 65),
    );
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) {
      final palette = Theme.of(context).extension<GalaxyPalette>()!;
      final options = controller.speechLanguages;
      final selected = controller.speechLanguage;
      final valid = options.any(
        (option) => option['code']?.toString() == selected,
      );

      Widget languageRow(
        Map<String, dynamic> option, {
        bool selectedItem = false,
      }) {
        final code = option['code']?.toString() ?? '';
        final name = option['name']?.toString() ?? code;
        return Row(
          children: [
            Container(
              width: 34,
              height: 27,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: palette.accent.withValues(alpha: .09),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: palette.border.withValues(alpha: .8)),
              ),
              child: Text(_flagFor(code), style: const TextStyle(fontSize: 16)),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                name,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 13,
                  fontWeight: selectedItem ? FontWeight.w700 : FontWeight.w500,
                ),
              ),
            ),
            if (code.isNotEmpty)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: palette.panel,
                  borderRadius: BorderRadius.circular(7),
                  border: Border.all(color: palette.border),
                ),
                child: Text(
                  code.toUpperCase(),
                  style: TextStyle(
                    color: palette.textSecondary,
                    fontSize: 9,
                    fontWeight: FontWeight.w800,
                    letterSpacing: .5,
                  ),
                ),
              ),
          ],
        );
      }

      return Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: palette.surface,
          borderRadius: BorderRadius.circular(15),
          border: Border.all(color: palette.border),
          boxShadow: [
            BoxShadow(
              color: palette.accent.withValues(alpha: .035),
              blurRadius: 20,
            ),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 34,
                  height: 34,
                  decoration: BoxDecoration(
                    color: palette.accent.withValues(alpha: .12),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Icon(
                    Icons.translate_rounded,
                    color: palette.accent,
                    size: 18,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Speech recognition language',
                    style: TextStyle(
                      color: palette.textPrimary,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                if (valid) _selectedBadge(palette),
              ],
            ),
            const SizedBox(height: 9),
            Text(
              'Auto detects the spoken language. Hinglish is the default; English and Hindi can also be selected.',
              style: TextStyle(
                fontSize: 11.5,
                height: 1.4,
                color: palette.textSecondary,
              ),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: valid ? selected : null,
              isExpanded: true,
              menuMaxHeight: 420,
              dropdownColor: palette.surface,
              borderRadius: BorderRadius.circular(14),
              icon: Icon(Icons.expand_more_rounded, color: palette.accent),
              decoration: InputDecoration(
                labelText: 'Recognition language',
                filled: true,
                fillColor: palette.background,
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 13,
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                  borderSide: BorderSide(color: palette.border),
                ),
                focusedBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                  borderSide: BorderSide(color: palette.accent, width: 1.4),
                ),
              ),
              selectedItemBuilder: (context) => options
                  .map(
                    (option) => Align(
                      alignment: Alignment.centerLeft,
                      child: languageRow(option, selectedItem: true),
                    ),
                  )
                  .toList(),
              items: options
                  .map(
                    (option) => DropdownMenuItem<String>(
                      value: option['code']?.toString(),
                      child: languageRow(option),
                    ),
                  )
                  .toList(),
              onChanged: (value) {
                if (value != null) controller.updateSpeechLanguage(value);
              },
            ),
            if (options.isEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  'Connect to the backend to load supported languages.',
                  style: TextStyle(
                    fontSize: 11,
                    color: palette.accentSecondary,
                  ),
                ),
              ),
          ],
        ),
      );
    },
  );

  Widget _selectedBadge(GalaxyPalette palette) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
    decoration: BoxDecoration(
      color: palette.accent.withValues(alpha: .1),
      borderRadius: BorderRadius.circular(99),
      border: Border.all(color: palette.accent.withValues(alpha: .28)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.check_circle_rounded, size: 12, color: palette.accent),
        const SizedBox(width: 4),
        Text(
          'READY',
          style: TextStyle(
            color: palette.accent,
            fontSize: 8,
            fontWeight: FontWeight.w800,
            letterSpacing: .5,
          ),
        ),
      ],
    ),
  );
}
