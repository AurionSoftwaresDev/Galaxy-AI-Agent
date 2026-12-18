import 'package:flutter/material.dart';

import '../../models/chat_message.dart';
import '../../../../theme/galaxy_theme.dart';
import 'formatted_assistant_content.dart';

/// Individual message bubble in the conversation panel.
class ChatBubble extends StatelessWidget {
  final ChatMessage message;

  /// Backend URL used to fetch generated image previews.
  final String imageBaseUrl;

  const ChatBubble({
    super.key,
    required this.message,
    this.imageBaseUrl = 'http://127.0.0.1:8000',
  });

  @override
  Widget build(BuildContext context) {
    final isUser = message.role == ChatRole.user;
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    // Image IDs stay in persisted message text; hide the internal marker from the bubble.
    final imageIds = RegExp(r'\[\[GALAXY_IMAGE:([0-9a-f]{32})\]\]')
        .allMatches(message.content)
        .map((match) => match.group(1)!)
        .toSet()
        .toList();
    final visibleContent = message.content
        .replaceAll(RegExp(r'\[\[GALAXY_IMAGE:[0-9a-f]{32}\]\]'), '')
        .trim();

    return Column(
      crossAxisAlignment: isUser
          ? CrossAxisAlignment.end
          : CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(bottom: 4),
          child: Text(
            isUser ? 'You' : 'Galaxy AI',
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w500,
              color: isUser ? const Color(0xFF64748B) : const Color(0xFF22D3EE),
            ),
          ),
        ),
        Container(
          width: isUser ? null : double.infinity,
          constraints: BoxConstraints(maxWidth: isUser ? 295 : 640),
          padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 10),
          decoration: BoxDecoration(
            color: isUser
                ? const Color(0xFF0E7490).withValues(alpha: 0.28)
                : palette.panel,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: message.isError
                  ? const Color(0xFFF43F5E).withValues(alpha: 0.45)
                  : isUser
                  ? const Color(0xFF06B6D4).withValues(alpha: 0.35)
                  : palette.border,
            ),
          ),
          child: message.content.isEmpty && message.isStreaming
              ? const SizedBox(
                  height: 18,
                  width: 36,
                  child: Center(
                    child: LinearProgressIndicator(
                      minHeight: 2,
                      backgroundColor: Color(0xFF1E293B),
                      valueColor: AlwaysStoppedAnimation<Color>(
                        Color(0xFF22D3EE),
                      ),
                    ),
                  ),
                )
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    if (visibleContent.isNotEmpty)
                      FormattedAssistantContent(
                        text: visibleContent,
                        textColor: message.isError
                            ? const Color(0xFFFDA4AF)
                            : palette.textPrimary,
                      ),
                    for (final imageId in imageIds) ...[
                      if (visibleContent.isNotEmpty) const SizedBox(height: 10),
                      Builder(
                        builder: (context) {
                          // The same URL is used for the inline preview and enlarged viewer.
                          final imageUrl = Uri.parse(imageBaseUrl)
                              .resolve('/generated-images/$imageId')
                              .toString();
                          return GestureDetector(
                            onTap: () => showDialog<void>(
                              context: context,
                              builder: (dialogContext) => Dialog(
                                backgroundColor: const Color(0xFF07090E),
                                child: InteractiveViewer(
                                  child: Image.network(
                                    imageUrl,
                                    fit: BoxFit.contain,
                                  ),
                                ),
                              ),
                            ),
                            child: ClipRRect(
                              borderRadius: BorderRadius.circular(9),
                              child: Image.network(
                                imageUrl,
                                width: 270,
                                fit: BoxFit.contain,
                                loadingBuilder: (context, child, progress) =>
                                    progress == null
                                    ? child
                                    : const SizedBox(
                                        height: 160,
                                        width: 270,
                                        child: Center(
                                          child: CircularProgressIndicator(
                                            strokeWidth: 2,
                                          ),
                                        ),
                                      ),
                                errorBuilder: (_, __, ___) => Container(
                                  width: 270,
                                  padding: const EdgeInsets.all(10),
                                  color: const Color(0xFF0B1220),
                                  child: const Text(
                                    'Image preview unavailable. Check that the Galaxy server is running.',
                                    style: TextStyle(
                                      color: Color(0xFFFDA4AF),
                                      fontSize: 11,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                          );
                        },
                      ),
                    ],
                  ],
                ),
        ),
      ],
    );
  }
}
