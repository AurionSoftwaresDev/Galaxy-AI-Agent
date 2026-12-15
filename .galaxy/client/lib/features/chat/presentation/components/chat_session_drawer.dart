import 'package:flutter/material.dart';

/// Searchable list of saved chats and their session actions.
class ChatSessionDrawer extends StatefulWidget {
    final List<Map<String, dynamic>> sessions;
    final int? currentChatId;
    final TextEditingController searchController;
    final Future<void> Function(int chatId, String title)? onSelectChat;
    final VoidCallback onCreateChat;
    final void Function(int chatId, String title) onRenameChat;
    final void Function(int chatId, String title) onDeleteChat;
    final VoidCallback onCloseDrawer;

    const ChatSessionDrawer({
        super.key,
        required this.sessions,
        required this.currentChatId,
        required this.searchController,
        required this.onCreateChat,
        required this.onRenameChat,
        required this.onDeleteChat,
        required this.onCloseDrawer,
        this.onSelectChat,
    });

    @override
    State<ChatSessionDrawer> createState() => _ChatSessionDrawerState();
}

class _ChatSessionDrawerState extends State<ChatSessionDrawer> {
    String _formatDate(dynamic raw) {
        if (raw == null) return '';

        final value = raw.toString();
        final date = DateTime.tryParse(value);
        if (date == null) {
            return value.substring(0, value.length > 10 ? 10 : value.length);
        }

        final now = DateTime.now();
        if (date.year == now.year && date.month == now.month && date.day == now.day) {
            final hour = date.hour.toString().padLeft(2, '0');
            final minute = date.minute.toString().padLeft(2, '0');
            return '$hour:$minute';
        }
        return '${date.month}/${date.day}';
    }

    @override
    Widget build(BuildContext context) {
        final query = widget.searchController.text.toLowerCase().trim();
        final sessions = widget.sessions.where((session) {
            final title = (session['title'] ?? '').toString().toLowerCase();
            return query.isEmpty || title.contains(query);
        }).toList();

        return Container(
            constraints: const BoxConstraints(maxHeight: 220),
            decoration: const BoxDecoration(
                color: Color(0xFF060912),
                border: Border(
                    bottom: BorderSide(color: Color(0xFF1E293B), width: 1),
                ),
            ),
            child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                    Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        decoration: BoxDecoration(
                            color: const Color(0xFF0B101D).withValues(alpha: 0.7),
                            border: const Border(
                                bottom: BorderSide(color: Color(0xFF334155), width: 0.5),
                            ),
                        ),
                        child: Row(
                            children: [
                                Expanded(
                                    child: Container(
                                        height: 28,
                                        padding: const EdgeInsets.symmetric(horizontal: 8),
                                        decoration: BoxDecoration(
                                            color: const Color(0xFF0F172A),
                                            borderRadius: BorderRadius.circular(6),
                                            border: Border.all(
                                                color: const Color(0xFF334155),
                                                width: 0.7,
                                            ),
                                        ),
                                        child: Row(
                                            children: [
                                                const Icon(
                                                    Icons.search_rounded,
                                                    size: 13,
                                                    color: Color(0xFF94A3B8),
                                                ),
                                                const SizedBox(width: 6),
                                                Expanded(
                                                    child: TextField(
                                                        controller: widget.searchController,
                                                        onChanged: (_) => setState(() {}),
                                                        style: const TextStyle(
                                                            fontSize: 11,
                                                            color: Color(0xFFF1F5F9),
                                                        ),
                                                        decoration: const InputDecoration(
                                                            hintText: 'Search conversations...',
                                                            hintStyle: TextStyle(
                                                                fontSize: 11,
                                                                color: Color(0xFF64748B),
                                                            ),
                                                            border: InputBorder.none,
                                                            isDense: true,
                                                            contentPadding: EdgeInsets.zero,
                                                        ),
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ),
                                ),
                                const SizedBox(width: 6),
                                Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(
                                        color: const Color(0xFF06B6D4).withValues(alpha: 0.12),
                                        borderRadius: BorderRadius.circular(10),
                                        border: Border.all(
                                            color: const Color(0xFF06B6D4).withValues(alpha: 0.3),
                                        ),
                                    ),
                                    child: Text(
                                        '${widget.sessions.length} Chats',
                                        style: const TextStyle(
                                            fontSize: 10,
                                            color: Color(0xFF06B6D4),
                                            fontWeight: FontWeight.w500,
                                        ),
                                    ),
                                ),
                                IconButton(
                                    onPressed: widget.onCreateChat,
                                    tooltip: 'New conversation',
                                    icon: const Icon(
                                        Icons.add_rounded,
                                        size: 15,
                                        color: Color(0xFF06B6D4),
                                    ),
                                    constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
                                    padding: EdgeInsets.zero,
                                ),
                            ],
                        ),
                    ),
                    Flexible(
                        child: sessions.isEmpty
                            ? const Padding(
                                padding: EdgeInsets.all(16),
                                child: Text(
                                    'No conversations found',
                                    style: TextStyle(fontSize: 11, color: Color(0xFF64748B)),
                                ),
                            )
                            : ListView.builder(
                                shrinkWrap: true,
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                                itemCount: sessions.length,
                                itemBuilder: (context, index) {
                                    final session = sessions[index];
                                    final id = (session['id'] as num?)?.toInt() ?? 0;
                                    final title = (session['title'] as String?) ?? 'Untitled Chat';
                                    final isActive = id == widget.currentChatId;

                                    return InkWell(
                                        onTap: () {
                                            widget.onSelectChat?.call(id, title);
                                            widget.onCloseDrawer();
                                        },
                                        borderRadius: BorderRadius.circular(6),
                                        child: Container(
                                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                                            margin: const EdgeInsets.only(bottom: 2),
                                            decoration: BoxDecoration(
                                                color: isActive
                                                    ? const Color(0xFF0E7490).withValues(alpha: 0.22)
                                                    : Colors.transparent,
                                                borderRadius: BorderRadius.circular(6),
                                                border: Border.all(
                                                    color: isActive
                                                        ? const Color(0xFF06B6D4).withValues(alpha: 0.5)
                                                        : Colors.transparent,
                                                ),
                                            ),
                                            child: Row(
                                                children: [
                                                    Expanded(
                                                        child: Column(
                                                            crossAxisAlignment: CrossAxisAlignment.start,
                                                            children: [
                                                                Text(
                                                                    title,
                                                                    maxLines: 1,
                                                                    overflow: TextOverflow.ellipsis,
                                                                    style: TextStyle(
                                                                        fontSize: 11.5,
                                                                        fontWeight: isActive
                                                                            ? FontWeight.w600
                                                                            : FontWeight.w500,
                                                                        color: isActive
                                                                            ? const Color(0xFF38BDF8)
                                                                            : const Color(0xFFE2E8F0),
                                                                    ),
                                                                ),
                                                                Text(
                                                                    _formatDate(
                                                                        session['updated_at'] ??
                                                                            session['created_at'],
                                                                    ),
                                                                    style: const TextStyle(
                                                                        fontSize: 9.5,
                                                                        color: Color(0xFF64748B),
                                                                    ),
                                                                ),
                                                            ],
                                                        ),
                                                    ),
                                                    IconButton(
                                                        icon: const Icon(
                                                            Icons.edit_outlined,
                                                            size: 12,
                                                            color: Color(0xFF94A3B8),
                                                        ),
                                                        constraints: const BoxConstraints(
                                                            minWidth: 20,
                                                            minHeight: 20,
                                                        ),
                                                        padding: EdgeInsets.zero,
                                                        onPressed: () =>
                                                            widget.onRenameChat(id, title),
                                                    ),
                                                    IconButton(
                                                        icon: const Icon(
                                                            Icons.delete_outline_rounded,
                                                            size: 12,
                                                            color: Color(0xFFEF4444),
                                                        ),
                                                        constraints: const BoxConstraints(
                                                            minWidth: 20,
                                                            minHeight: 20,
                                                        ),
                                                        padding: EdgeInsets.zero,
                                                        onPressed: () =>
                                                            widget.onDeleteChat(id, title),
                                                    ),
                                                ],
                                            ),
                                        ),
                                    );
                                },
                            ),
                    ),
                ],
            ),
        );
    }
}
