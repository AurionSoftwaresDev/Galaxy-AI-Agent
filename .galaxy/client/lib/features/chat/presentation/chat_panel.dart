import 'package:flutter/material.dart';

import '../../../models/assistant_state.dart';
import '../models/chat_message.dart';
import '../models/generated_image.dart';
import 'components/chat_composer.dart';
import 'components/chat_image_gallery.dart';
import 'components/chat_messages_view.dart';
import 'components/chat_session_drawer.dart';

export 'components/chat_bubble.dart';
export 'components/chat_composer.dart';
export 'components/quick_prompt_card.dart';
export '../models/default_prompt_item.dart';

/// Left-side desktop chat panel for conversing with Galaxy AI via
/// `WS /ws/assistant` (`{"content": prompt}`) and `POST /agent/generate`.
class ChatPanel extends StatefulWidget {
    final List<ChatMessage> messages;
    final AssistantState assistantState;
    final ValueChanged<String> onSendMessage;
    final VoidCallback onClearHistory;
    final VoidCallback onClosePanel;
    final ValueChanged<bool>? onInputFocusChanged;
    final List<Map<String, dynamic>> chatSessions;
    final int? currentChatId;
    final String currentChatTitle;
    /// Base address for loading image artifacts produced by this chat's backend.
    final String imageBaseUrl;
    final List<GeneratedImage> generatedImages;
    final Future<void> Function()? onRefreshImages;
    final Future<void> Function([String? title])? onCreateChat;
    final Future<void> Function(int chatId, String title)? onSelectChat;
    final Future<bool> Function(int chatId, String newTitle)? onRenameChat;
    final Future<bool> Function(int chatId, String title)? onDeleteChat;

    const ChatPanel({
        super.key,
        required this.messages,
        required this.assistantState,
        required this.onSendMessage,
        required this.onClearHistory,
        required this.onClosePanel,
        this.onInputFocusChanged,
        this.chatSessions = const [],
        this.currentChatId,
        this.currentChatTitle = 'Untitled Chat',
        this.imageBaseUrl = 'http://127.0.0.1:8000',
        this.generatedImages = const [],
        this.onRefreshImages,
        this.onCreateChat,
        this.onSelectChat,
        this.onRenameChat,
        this.onDeleteChat,
    });

    @override
    State<ChatPanel> createState() => _ChatPanelState();
}

class _ChatPanelState extends State<ChatPanel> {
    final TextEditingController _inputController = TextEditingController();
    final ScrollController _scrollController = ScrollController();
    final FocusNode _inputFocusNode = FocusNode();
    final TextEditingController _searchController = TextEditingController();
    bool _isDrawerOpen = false;
    bool _showImages = false;

    /// Renders one compact navigation choice for the panel sections.
    Widget _buildSectionTab(
        String label,
        IconData icon,
        bool isSelected,
        VoidCallback onTap,
    ) {
        return InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(7),
            child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
                decoration: BoxDecoration(
                    color: isSelected
                        ? const Color(0xFF0E7490).withValues(alpha: 0.2)
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(7),
                ),
                child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                        Icon(icon, size: 13,
                            color: isSelected
                                ? const Color(0xFF22D3EE)
                                : const Color(0xFF64748B)),
                        const SizedBox(width: 5),
                        Text(label,
                            style: TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: isSelected
                                    ? const Color(0xFFBAF3FA)
                                    : const Color(0xFF94A3B8),
                            )),
                    ],
                ),
            ),
        );
    }

    @override
    void initState() {
        super.initState();
        _inputFocusNode.addListener(_handleFocusChange);
        _inputController.addListener(_handleTextChange);
        _searchController.addListener(_handleTextChange);
    }

    void _handleTextChange() {
        if (mounted) {
            setState(() {});
        }
    }

    void _handleFocusChange() {
        if (mounted) {
            setState(() {});
        }
        widget.onInputFocusChanged?.call(_inputFocusNode.hasFocus);
    }

    @override
    void didUpdateWidget(covariant ChatPanel oldWidget) {
        super.didUpdateWidget(oldWidget);
        final addedMessage = widget.messages.length != oldWidget.messages.length;
        final lastMessageChanged = widget.messages.isNotEmpty &&
            oldWidget.messages.isNotEmpty &&
            widget.messages.last.content != oldWidget.messages.last.content;

        if (addedMessage) {
            _scrollToBottom();
        } else if (lastMessageChanged) {
            // Streaming updates arrive in batches; avoid restarting an animation each time.
            _scrollToBottom(animate: false);
        }
    }

    void _scrollToBottom({bool animate = true}) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
            if (_scrollController.hasClients) {
                final bottom = _scrollController.position.maxScrollExtent;
                if (animate) {
                    _scrollController.animateTo(
                        bottom,
                        duration: const Duration(milliseconds: 180),
                        curve: Curves.easeOutCubic,
                    );
                } else {
                    _scrollController.jumpTo(bottom);
                }
            }
        });
    }

    void _handleSubmit() {
        final text = _inputController.text.trim();
        if (text.isEmpty) return;
        _inputController.clear();
        widget.onSendMessage(text);
        _inputFocusNode.requestFocus();
    }

    void _showCreateChatDialog() {
        final controller = TextEditingController();
        showDialog(
            context: context,
            builder: (ctx) => AlertDialog(
                backgroundColor: const Color(0xFF0B0E17),
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Color(0xFF1E293B)),
                ),
                title: const Text(
                    'New Conversation',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Color(0xFFF1F5F9)),
                ),
                content: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                        const Text(
                            'Conversation Title',
                            style: TextStyle(fontSize: 11, color: Color(0xFF94A3B8)),
                        ),
                        const SizedBox(height: 6),
                        TextField(
                            controller: controller,
                            autofocus: true,
                            style: const TextStyle(fontSize: 13, color: Color(0xFFF1F5F9)),
                            decoration: InputDecoration(
                                hintText: 'e.g. Code Review, System Audit...',
                                hintStyle: const TextStyle(fontSize: 12, color: Color(0xFF64748B)),
                                filled: true,
                                fillColor: const Color(0xFF111827),
                                border: OutlineInputBorder(
                                    borderRadius: BorderRadius.circular(8),
                                    borderSide: const BorderSide(color: Color(0xFF1E293B)),
                                ),
                                focusedBorder: OutlineInputBorder(
                                    borderRadius: BorderRadius.circular(8),
                                    borderSide: const BorderSide(color: Color(0xFF06B6D4)),
                                ),
                                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                            ),
                            onSubmitted: (val) {
                                Navigator.of(ctx).pop();
                                widget.onCreateChat?.call(val.trim().isEmpty ? 'Untitled Chat' : val.trim());
                            },
                        ),
                    ],
                ),
                actions: [
                    TextButton(
                        onPressed: () => Navigator.of(ctx).pop(),
                        child: const Text('Cancel', style: TextStyle(color: Color(0xFF94A3B8))),
                    ),
                    ElevatedButton(
                        style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFF06B6D4),
                            foregroundColor: const Color(0xFF07090E),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: () {
                            Navigator.of(ctx).pop();
                            final val = controller.text.trim();
                            widget.onCreateChat?.call(val.isEmpty ? 'Untitled Chat' : val);
                        },
                        child: const Text('Create Chat', style: TextStyle(fontWeight: FontWeight.w600)),
                    ),
                ],
            ),
        );
    }

    void _showRenameChatDialog(int chatId, String currentTitle) {
        final controller = TextEditingController(text: currentTitle);
        showDialog(
            context: context,
            builder: (ctx) => AlertDialog(
                backgroundColor: const Color(0xFF0B0E17),
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Color(0xFF1E293B)),
                ),
                title: const Text(
                    'Rename Conversation',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Color(0xFFF1F5F9)),
                ),
                content: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                        const Text(
                            'New Title',
                            style: TextStyle(fontSize: 11, color: Color(0xFF94A3B8)),
                        ),
                        const SizedBox(height: 6),
                        TextField(
                            controller: controller,
                            autofocus: true,
                            style: const TextStyle(fontSize: 13, color: Color(0xFFF1F5F9)),
                            decoration: InputDecoration(
                                filled: true,
                                fillColor: const Color(0xFF111827),
                                border: OutlineInputBorder(
                                    borderRadius: BorderRadius.circular(8),
                                    borderSide: const BorderSide(color: Color(0xFF1E293B)),
                                ),
                                focusedBorder: OutlineInputBorder(
                                    borderRadius: BorderRadius.circular(8),
                                    borderSide: const BorderSide(color: Color(0xFF06B6D4)),
                                ),
                                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                            ),
                            onSubmitted: (val) {
                                Navigator.of(ctx).pop();
                                if (val.trim().isNotEmpty) {
                                    widget.onRenameChat?.call(chatId, val.trim());
                                }
                            },
                        ),
                    ],
                ),
                actions: [
                    TextButton(
                        onPressed: () => Navigator.of(ctx).pop(),
                        child: const Text('Cancel', style: TextStyle(color: Color(0xFF94A3B8))),
                    ),
                    ElevatedButton(
                        style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFF06B6D4),
                            foregroundColor: const Color(0xFF07090E),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: () {
                            Navigator.of(ctx).pop();
                            final val = controller.text.trim();
                            if (val.isNotEmpty) {
                                widget.onRenameChat?.call(chatId, val);
                            }
                        },
                        child: const Text('Save Title', style: TextStyle(fontWeight: FontWeight.w600)),
                    ),
                ],
            ),
        );
    }

    void _showDeleteChatDialog(int chatId, String title) {
        showDialog(
            context: context,
            builder: (ctx) => AlertDialog(
                backgroundColor: const Color(0xFF0B0E17),
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Color(0xFF1E293B)),
                ),
                title: const Text(
                    'Delete Conversation',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Color(0xFFEF4444)),
                ),
                content: Text(
                    'Are you sure you want to delete "$title"? All recorded messages will be permanently deleted from the database.',
                    style: const TextStyle(fontSize: 12.5, color: Color(0xFF94A3B8), height: 1.4),
                ),
                actions: [
                    TextButton(
                        onPressed: () => Navigator.of(ctx).pop(),
                        child: const Text('Cancel', style: TextStyle(color: Color(0xFF94A3B8))),
                    ),
                    ElevatedButton(
                        style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xFFDC2626),
                            foregroundColor: Colors.white,
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: () {
                            Navigator.of(ctx).pop();
                            widget.onDeleteChat?.call(chatId, title);
                        },
                        child: const Text('Delete Chat', style: TextStyle(fontWeight: FontWeight.w600)),
                    ),
                ],
            ),
        );
    }

    @override
    void dispose() {
        _inputFocusNode.removeListener(_handleFocusChange);
        _inputController.removeListener(_handleTextChange);
        _searchController.removeListener(_handleTextChange);
        widget.onInputFocusChanged?.call(false);
        _inputController.dispose();
        _scrollController.dispose();
        _inputFocusNode.dispose();
        _searchController.dispose();
        super.dispose();
    }

    @override
    Widget build(BuildContext context) {
        return Container(
            width: 360,
            decoration: const BoxDecoration(
                color: Color(0xFF0A0D16),
                border: Border(
                    right: BorderSide(
                        color: Color(0xFF1E293B),
                        width: 1,
                    ),
                ),
            ),
            child: Column(
                children: [
                    // 1. Top Panel Header
                    Container(
                        height: 56,
                        padding: const EdgeInsets.symmetric(horizontal: 14),
                        decoration: const BoxDecoration(
                            border: Border(
                                bottom: BorderSide(
                                    color: Color(0xFF1E293B),
                                    width: 1,
                                ),
                            ),
                        ),
                        child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                                Row(
                                    children: [
                                        // Stylized Chat Logo Badge
                                        Container(
                                            width: 28,
                                            height: 28,
                                            decoration: BoxDecoration(
                                                gradient: const LinearGradient(
                                                    begin: Alignment.topLeft,
                                                    end: Alignment.bottomRight,
                                                    colors: [
                                                        Color(0xFF06B6D4),
                                                        Color(0xFF2563EB),
                                                    ],
                                                ),
                                                borderRadius:
                                                    BorderRadius.circular(8),
                                                boxShadow: [
                                                    BoxShadow(
                                                        color: const Color(0xFF06B6D4)
                                                            .withValues(alpha: 0.28),
                                                        blurRadius: 8,
                                                    ),
                                                ],
                                            ),
                                            child: const Center(
                                                child: Icon(
                                                    Icons.forum_rounded,
                                                    size: 15,
                                                    color: Color(0xFF07090E),
                                                ),
                                            ),
                                        ),
                                        const SizedBox(width: 10),
                                        const Column(
                                            mainAxisAlignment:
                                                MainAxisAlignment.center,
                                            crossAxisAlignment:
                                                CrossAxisAlignment.start,
                                            children: [
                                                Text(
                                                    'Galaxy Chat',
                                                    style: TextStyle(
                                                        fontSize: 13.5,
                                                        fontWeight:
                                                            FontWeight.w600,
                                                        letterSpacing: 0.2,
                                                        color:
                                                            Color(0xFFF1F5F9),
                                                    ),
                                                ),
                                                Text(
                                                    'AI Direct Channel',
                                                    style: TextStyle(
                                                        fontSize: 10,
                                                        letterSpacing: 0.3,
                                                        color:
                                                            Color(0xFF06B6D4),
                                                        fontWeight:
                                                            FontWeight.w500,
                                                    ),
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                        if (widget.messages.isNotEmpty)
                                            IconButton(
                                                onPressed:
                                                    widget.onClearHistory,
                                                tooltip: 'Clear chat history',
                                                icon: const Icon(
                                                    Icons.delete_sweep_outlined,
                                                    size: 17,
                                                    color: Color(0xFF64748B),
                                                ),
                                                constraints:
                                                    const BoxConstraints(
                                                    minWidth: 28,
                                                    minHeight: 28,
                                                ),
                                                padding: EdgeInsets.zero,
                                            ),
                                        const SizedBox(width: 4),
                                        IconButton(
                                            onPressed: widget.onClosePanel,
                                            tooltip: 'Collapse chat panel',
                                            icon: const Icon(
                                                Icons.chevron_left_rounded,
                                                size: 20,
                                                color: Color(0xFF64748B),
                                            ),
                                            constraints:
                                                const BoxConstraints(
                                                minWidth: 28,
                                                minHeight: 28,
                                            ),
                                            padding: EdgeInsets.zero,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),

                    // Switch between the conversation and the saved image library.
                    Container(
                        height: 42,
                        padding: const EdgeInsets.symmetric(horizontal: 12),
                        decoration: const BoxDecoration(
                            border: Border(bottom: BorderSide(color: Color(0xFF1E293B))),
                        ),
                        child: Row(
                            children: [
                                _buildSectionTab('Chat', Icons.chat_bubble_outline,
                                    !_showImages, () => setState(() => _showImages = false)),
                                const SizedBox(width: 8),
                                _buildSectionTab(
                                    'Generated Images ${widget.generatedImages.isEmpty ? '' : '(${widget.generatedImages.length})'}',
                                    Icons.photo_library_outlined,
                                    _showImages,
                                    () {
                                        setState(() {
                                            _showImages = true;
                                            _isDrawerOpen = false;
                                        });
                                        widget.onRefreshImages?.call();
                                    },
                                ),
                            ],
                        ),
                    ),

                    // 1.5 Sub-Bar for Active Conversation & Quick Controls
                    if (!_showImages)
                    Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        decoration: const BoxDecoration(
                            color: Color(0xFF080C16),
                            border: Border(
                                bottom: BorderSide(
                                    color: Color(0xFF1E293B),
                                    width: 1,
                                ),
                            ),
                        ),
                        child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                                // Active Chat Pill
                                InkWell(
                                    onTap: () {
                                        setState(() {
                                            _isDrawerOpen = !_isDrawerOpen;
                                        });
                                    },
                                    borderRadius: BorderRadius.circular(7),
                                    child: Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                        decoration: BoxDecoration(
                                            color: _isDrawerOpen
                                                ? const Color(0xFF0E7490).withValues(alpha: 0.28)
                                                : const Color(0xFF0F172A).withValues(alpha: 0.85),
                                            borderRadius: BorderRadius.circular(7),
                                            border: Border.all(
                                                color: _isDrawerOpen
                                                    ? const Color(0xFF06B6D4).withValues(alpha: 0.7)
                                                    : const Color(0xFF334155).withValues(alpha: 0.8),
                                            ),
                                        ),
                                        constraints: const BoxConstraints(maxWidth: 175),
                                        child: Row(
                                            mainAxisSize: MainAxisSize.min,
                                            children: [
                                                Container(
                                                    width: 6,
                                                    height: 6,
                                                    decoration: const BoxDecoration(
                                                        color: Color(0xFF06B6D4),
                                                        shape: BoxShape.circle,
                                                    ),
                                                ),
                                                const SizedBox(width: 6),
                                                Flexible(
                                                    child: Text(
                                                        widget.currentChatTitle,
                                                        maxLines: 1,
                                                        overflow: TextOverflow.ellipsis,
                                                        style: const TextStyle(
                                                            fontSize: 11.5,
                                                            fontWeight: FontWeight.w500,
                                                            color: Color(0xFFF1F5F9),
                                                        ),
                                                    ),
                                                ),
                                                const SizedBox(width: 4),
                                                Icon(
                                                    _isDrawerOpen
                                                        ? Icons.keyboard_arrow_up_rounded
                                                        : Icons.keyboard_arrow_down_rounded,
                                                    size: 14,
                                                    color: _isDrawerOpen
                                                        ? const Color(0xFF22D3EE)
                                                        : const Color(0xFF94A3B8),
                                                ),
                                            ],
                                        ),
                                    ),
                                ),
                                // Quick action buttons (New, Rename, Delete)
                                Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                        InkWell(
                                            onTap: _showCreateChatDialog,
                                            borderRadius: BorderRadius.circular(6),
                                            child: Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3.5),
                                                decoration: BoxDecoration(
                                                    color: const Color(0xFF06B6D4).withValues(alpha: 0.12),
                                                    borderRadius: BorderRadius.circular(6),
                                                    border: Border.all(
                                                        color: const Color(0xFF06B6D4).withValues(alpha: 0.35),
                                                    ),
                                                ),
                                                child: const Row(
                                                    mainAxisSize: MainAxisSize.min,
                                                    children: [
                                                        Icon(Icons.add_rounded, size: 12, color: Color(0xFF22D3EE)),
                                                        SizedBox(width: 3),
                                                        Text(
                                                            'New',
                                                            style: TextStyle(
                                                                fontSize: 11,
                                                                fontWeight: FontWeight.w500,
                                                                color: Color(0xFF22D3EE),
                                                            ),
                                                        ),
                                                    ],
                                                ),
                                            ),
                                        ),
                                        const SizedBox(width: 4),
                                        IconButton(
                                            onPressed: () {
                                                if (widget.currentChatId != null) {
                                                    _showRenameChatDialog(widget.currentChatId!, widget.currentChatTitle);
                                                }
                                            },
                                            tooltip: 'Rename active chat',
                                            icon: const Icon(Icons.edit_outlined, size: 14, color: Color(0xFF94A3B8)),
                                            constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
                                            padding: EdgeInsets.zero,
                                        ),
                                        IconButton(
                                            onPressed: () {
                                                if (widget.currentChatId != null) {
                                                    _showDeleteChatDialog(widget.currentChatId!, widget.currentChatTitle);
                                                }
                                            },
                                            tooltip: 'Delete active chat',
                                            icon: const Icon(Icons.delete_outline_rounded, size: 14, color: Color(0xFF94A3B8)),
                                            constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
                                            padding: EdgeInsets.zero,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),

                    if (!_showImages && _isDrawerOpen)
                        ChatSessionDrawer(
                            sessions: widget.chatSessions,
                            currentChatId: widget.currentChatId,
                            searchController: _searchController,
                            onSelectChat: widget.onSelectChat,
                            onCreateChat: _showCreateChatDialog,
                            onRenameChat: _showRenameChatDialog,
                            onDeleteChat: _showDeleteChatDialog,
                            onCloseDrawer: () => setState(
                                () => _isDrawerOpen = false,
                            ),
                        ),

                    if (_showImages)
                        Expanded(
                            child: ChatImageGallery(
                                images: widget.generatedImages,
                                imageBaseUrl: widget.imageBaseUrl,
                                onRefreshImages: widget.onRefreshImages,
                            ),
                        )
                    else
                        Expanded(
                            child: ChatMessagesView(
                                messages: widget.messages,
                                scrollController: _scrollController,
                                imageBaseUrl: widget.imageBaseUrl,
                                onSelectPrompt: widget.onSendMessage,
                            ),
                        ),

                    // 3. Bottom Composer Input Bar (Auto-expanding with mathematical height scaling)
                    if (!_showImages)
                    ChatComposer(
                        inputController: _inputController,
                        inputFocusNode: _inputFocusNode,
                        onSubmit: _handleSubmit,
                    ),
                ],
            ),
        );
    }
}
