import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../../theme/galaxy_theme.dart';

class FormattedAssistantContent extends StatelessWidget {
  final String text;
  final Color textColor;

  const FormattedAssistantContent({
    super.key,
    required this.text,
    required this.textColor,
  });

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final fenced = RegExp(r'```([^\n`]*)\n([\s\S]*?)(?:```|$)');
    final matches = fenced.allMatches(text).toList();
    if (matches.isEmpty && RegExp(r'(^|\n)\s*[├└│]').hasMatch(text)) {
      return _CodeBlock(code: text, language: 'tree', palette: palette);
    }

    final children = <Widget>[];
    var offset = 0;
    for (final match in matches) {
      if (match.start > offset) {
        children.add(
          SelectableText(
            text.substring(offset, match.start).trimRight(),
            style: TextStyle(fontSize: 12.5, height: 1.48, color: textColor),
          ),
        );
      }
      children.add(
        _CodeBlock(
          code: match.group(2) ?? '',
          language: (match.group(1) ?? '').trim(),
          palette: palette,
        ),
      );
      offset = match.end;
    }
    if (offset < text.length) {
      children.add(
        SelectableText(
          text.substring(offset).trimLeft(),
          style: TextStyle(fontSize: 12.5, height: 1.48, color: textColor),
        ),
      );
    }
    if (children.isEmpty) {
      return SelectableText(
        text,
        style: TextStyle(fontSize: 12.5, height: 1.48, color: textColor),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        for (var i = 0; i < children.length; i++) ...[
          if (i > 0) const SizedBox(height: 9),
          children[i],
        ],
      ],
    );
  }
}

class _CodeBlock extends StatelessWidget {
  final String code;
  final String language;
  final GalaxyPalette palette;

  const _CodeBlock({
    required this.code,
    required this.language,
    required this.palette,
  });

  Future<void> _copy(BuildContext context) async {
    await Clipboard.setData(ClipboardData(text: code));
    if (!context.mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    messenger.hideCurrentSnackBar();
    messenger.showSnackBar(
      SnackBar(
        behavior: SnackBarBehavior.floating,
        backgroundColor: Colors.transparent,
        elevation: 0,
        padding: EdgeInsets.zero,
        margin: const EdgeInsets.fromLTRB(14, 0, 14, 14),
        duration: const Duration(milliseconds: 2200),
        content: Align(
          alignment: Alignment.center,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 340),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
              decoration: BoxDecoration(
                color: palette.panel,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: palette.accent.withValues(alpha: .38),
                ),
                boxShadow: [
                  BoxShadow(
                    color: palette.accent.withValues(alpha: .16),
                    blurRadius: 22,
                    spreadRadius: 1,
                  ),
                  BoxShadow(
                    color: Colors.black.withValues(alpha: .3),
                    blurRadius: 12,
                    offset: const Offset(0, 5),
                  ),
                ],
              ),
              child: Row(
                children: [
                  Container(
                    width: 28,
                    height: 28,
                    decoration: BoxDecoration(
                      color: palette.accent.withValues(alpha: .14),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      Icons.check_rounded,
                      size: 17,
                      color: palette.accent,
                    ),
                  ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          'Copied to clipboard',
                          style: TextStyle(
                            color: palette.textPrimary,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        Text(
                          language.isEmpty
                              ? 'Code is ready to paste'
                              : '$language code is ready to paste',
                          style: TextStyle(
                            color: palette.textSecondary,
                            fontSize: 10.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(
                    Icons.content_paste_rounded,
                    size: 16,
                    color: palette.accent.withValues(alpha: .8),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    clipBehavior: Clip.antiAlias,
    decoration: BoxDecoration(
      color: Color.lerp(palette.surface, palette.background, .35),
      border: Border.all(color: palette.border),
      borderRadius: BorderRadius.circular(9),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Container(
          height: 34,
          padding: const EdgeInsets.only(left: 11, right: 5),
          decoration: BoxDecoration(
            color: palette.panel.withValues(alpha: .72),
            border: Border(bottom: BorderSide(color: palette.border)),
          ),
          child: Row(
            children: [
              Icon(Icons.code_rounded, color: palette.accent, size: 15),
              const SizedBox(width: 7),
              Expanded(
                child: Text(
                  language.isEmpty ? 'Code' : language,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: palette.textSecondary,
                    fontSize: 10.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Copy code',
                visualDensity: VisualDensity.compact,
                constraints: const BoxConstraints.tightFor(
                  width: 30,
                  height: 30,
                ),
                padding: EdgeInsets.zero,
                onPressed: () => _copy(context),
                icon: Icon(Icons.copy_rounded, size: 15, color: palette.accent),
              ),
            ],
          ),
        ),
        ConstrainedBox(
          constraints: const BoxConstraints(maxHeight: 420),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: SingleChildScrollView(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: SelectableText(
                  code,
                  style: TextStyle(
                    color: palette.textPrimary,
                    fontSize: 11.5,
                    height: 1.5,
                    fontFamily: 'monospace',
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    ),
  );
}
