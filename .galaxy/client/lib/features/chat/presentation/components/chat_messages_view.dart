import 'package:flutter/material.dart';

import '../../models/chat_message.dart';
import '../../models/default_prompt_item.dart';
import 'chat_bubble.dart';
import 'quick_prompt_card.dart';

/// Displays either the quick prompt state or the active conversation transcript.
class ChatMessagesView extends StatelessWidget {
    final List<ChatMessage> messages;
    final ScrollController scrollController;
    final String imageBaseUrl;
    final ValueChanged<String> onSelectPrompt;

    const ChatMessagesView({
        super.key,
        required this.messages,
        required this.scrollController,
        required this.imageBaseUrl,
        required this.onSelectPrompt,
    });

    static const List<DefaultPromptItem> _defaultPrompts = [
        DefaultPromptItem(
            title: 'System Diagnostic & Health',
            prompt:
                'Inspect my system hardware, kernel information, CPU load, and available memory.',
            category: 'Terminal',
            icon: Icons.memory_rounded,
        ),
        DefaultPromptItem(
            title: 'Live Web Intelligence',
            prompt:
                "Perform a live web search for today's breaking AI and tech developments.",
            category: 'Web Search',
            icon: Icons.language_rounded,
        ),
        DefaultPromptItem(
            title: 'File System & Archive Manager',
            prompt:
                'Help me inspect directory trees, manage workspace files, and compress archives.',
            category: 'Files',
            icon: Icons.folder_zip_outlined,
        ),
        DefaultPromptItem(
            title: 'Desktop Terminal Automation',
            prompt:
                'Check active system processes and execute diagnostic commands safely.',
            category: 'System',
            icon: Icons.terminal_rounded,
        ),
    ];

    Widget _buildEmptyState() {
        return SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
            child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                    Row(
                        children: [
                            Container(
                                width: 34,
                                height: 34,
                                decoration: BoxDecoration(
                                    color: const Color(0xFF06B6D4).withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(8),
                                    border: Border.all(
                                        color: const Color(0xFF22D3EE).withValues(alpha: 0.35),
                                    ),
                                ),
                                child: const Icon(
                                    Icons.auto_awesome_rounded,
                                    size: 18,
                                    color: Color(0xFF22D3EE),
                                ),
                            ),
                            const SizedBox(width: 10),
                            const Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                    Text(
                                        'Galaxy AI Assistant',
                                        style: TextStyle(
                                            fontSize: 13.5,
                                            fontWeight: FontWeight.w600,
                                            color: Color(0xFFE2E8F0),
                                        ),
                                    ),
                                    Text(
                                        'Ready for voice or text interaction',
                                        style: TextStyle(
                                            fontSize: 11,
                                            color: Color(0xFF64748B),
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    const SizedBox(height: 16),
                    const Text(
                        'SUGGESTED ACTIONS',
                        style: TextStyle(
                            fontSize: 10.5,
                            fontWeight: FontWeight.w600,
                            letterSpacing: 0.8,
                            color: Color(0xFF475569),
                        ),
                    ),
                    const SizedBox(height: 10),
                    for (final promptItem in _defaultPrompts)
                        Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: QuickPromptCard(
                                item: promptItem,
                                onSelect: onSelectPrompt,
                            ),
                        ),
                ],
            ),
        );
    }

    @override
    Widget build(BuildContext context) {
        if (messages.isEmpty) return _buildEmptyState();

        return ListView.separated(
            controller: scrollController,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 18),
            itemCount: messages.length,
            separatorBuilder: (_, __) => const SizedBox(height: 14),
            itemBuilder: (context, index) => ChatBubble(
                message: messages[index],
                imageBaseUrl: imageBaseUrl,
            ),
        );
    }
}
