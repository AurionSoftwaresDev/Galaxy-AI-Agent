import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../api/backend_client.dart';
import '../models/chat_message.dart';
import '../models/generated_image.dart';

/// Owns chat history, session selection, and buffered message streaming.
class ChatController extends ChangeNotifier {
    final BackendClient _backendClient;

    final List<ChatMessage> _messages = [];
    final List<Map<String, dynamic>> _chatSessions = [];
    final List<GeneratedImage> _generatedImages = [];
    final StringBuffer _pendingStreamingDelta = StringBuffer();

    int? _currentChatId;
    String _currentChatTitle = 'New chat';
    bool _hasExplicitDraft = false;
    String? _activeStreamingMessageId;
    String? _pendingStreamingMessageId;
    String _streamingSubtitle = '';
    Timer? _streamingFlushTimer;

    ChatController({required BackendClient backendClient})
        : _backendClient = backendClient;

    List<ChatMessage> get messages => List.unmodifiable(_messages);
    List<Map<String, dynamic>> get chatSessions => List.unmodifiable(_chatSessions);
    List<GeneratedImage> get generatedImages => List.unmodifiable(_generatedImages);
    int? get currentChatId => _currentChatId;
    String get currentChatTitle => _currentChatTitle;
    String get streamingSubtitle => _streamingSubtitle;

    void clearChatHistory() {
        _discardPendingStreamingText();
        _messages.clear();
        _activeStreamingMessageId = null;
        _streamingSubtitle = '';
        notifyListeners();
    }

    Future<void> fetchAllChats() async {
        final sessions = await _backendClient.fetchAllChats();
        _chatSessions
            ..clear()
            ..addAll(sessions);

        if (_chatSessions.isNotEmpty) {
            if (_currentChatId == null && !_hasExplicitDraft) {
                final first = _chatSessions.first;
                final id = (first['id'] as num?)?.toInt() ?? 1;
                final title = first['title'] as String? ?? 'Untitled Chat';
                await selectChat(id, title);
            }
        } else if (_currentChatId == null) {
            _currentChatTitle = 'New chat';
        }

        notifyListeners();
    }

    Future<void> fetchGeneratedImages() async {
        final images = await _backendClient.fetchGeneratedImages();
        _generatedImages
            ..clear()
            ..addAll(images);
        notifyListeners();
    }

    Future<void> createNewChat([String? title]) async {
        _discardPendingStreamingText();

        final chatTitle = title?.trim();
        if (chatTitle == null || chatTitle.isEmpty) {
            _messages.clear();
            _activeStreamingMessageId = null;
            _streamingSubtitle = '';
            _currentChatId = null;
            _currentChatTitle = 'New chat';
            _hasExplicitDraft = true;
            notifyListeners();
            return;
        }

        final response = await _backendClient.createChat(chatTitle);
        final newId = (response?['Chat Id'] as num?)?.toInt();
        if (newId == null) {
            _currentChatId = null;
            _currentChatTitle = chatTitle;
            _hasExplicitDraft = true;
            notifyListeners();
            return;
        }

        final newTitle = response?['Chat Title'] as String? ?? chatTitle;
        _currentChatId = newId;
        _currentChatTitle = newTitle;
        _hasExplicitDraft = false;

        final sessions = await _backendClient.fetchAllChats();
        _chatSessions
            ..clear()
            ..addAll(sessions);
        if (!_chatSessions.any((chat) => chat['id'] == newId)) {
            final now = DateTime.now().toIso8601String();
            _chatSessions.insert(0, {
                'id': newId,
                'title': newTitle,
                'created_at': now,
                'updated_at': now,
            });
        }

        notifyListeners();
    }

    void preserveDraftDuringReconnect() {
        if (_currentChatId == null) _hasExplicitDraft = true;
    }

    Future<void> selectChat(int chatId, String title) async {
        _discardPendingStreamingText();
        _currentChatId = chatId;
        _currentChatTitle = title;
        _hasExplicitDraft = false;
        _messages.clear();
        _activeStreamingMessageId = null;
        _streamingSubtitle = '';

        final history = await _backendClient.loadChat(chatId, title);
        if (history != null && history['messages'] is List) {
            final rawMessages = history['messages'] as List;
            for (final item in rawMessages) {
                if (item is! Map) continue;

                final roleValue = item['role'] as String? ?? 'user';
                final role = roleValue == 'assistant'
                    ? ChatRole.assistant
                    : ChatRole.user;
                final timestamp = item['created_at'] != null
                    ? DateTime.tryParse(item['created_at'].toString()) ??
                        DateTime.now()
                    : DateTime.now();

                _messages.add(
                    ChatMessage(
                        id: 'msg_${item['id'] ?? DateTime.now().microsecondsSinceEpoch}',
                        role: role,
                        content: item['content'] as String? ?? '',
                        timestamp: timestamp,
                    ),
                );
            }
        }

        notifyListeners();
    }

    Future<bool> renameChat(int chatId, String newTitle) async {
        final trimmed = newTitle.trim();
        if (trimmed.isEmpty) return false;

        final success = await _backendClient.updateChatTitle(chatId, trimmed);
        if (!success) return false;

        if (_currentChatId == chatId) {
            _currentChatTitle = trimmed;
        }
        final index = _chatSessions.indexWhere((chat) => chat['id'] == chatId);
        if (index != -1) {
            _chatSessions[index]['title'] = trimmed;
        }
        notifyListeners();
        return true;
    }

    Future<bool> deleteChat(int chatId, String title) async {
        final success = await _backendClient.deleteChat(chatId, title);
        if (!success) return false;

        _chatSessions.removeWhere((chat) => chat['id'] == chatId);
        if (_currentChatId == chatId) {
            if (_chatSessions.isNotEmpty) {
                final nextChat = _chatSessions.first;
                final nextId = (nextChat['id'] as num?)?.toInt() ?? 1;
                final nextTitle = nextChat['title'] as String? ?? 'Untitled Chat';
                await selectChat(nextId, nextTitle);
            } else {
                await createNewChat();
            }
        }
        notifyListeners();
        return true;
    }

    void beginAssistantTurn(String prompt) {
        flushPendingStreamingText();

        final now = DateTime.now();
        final assistantMessageId = 'assistant_${now.microsecondsSinceEpoch + 1}';
        _messages
            ..add(
                ChatMessage(
                    id: 'user_${now.microsecondsSinceEpoch}',
                    role: ChatRole.user,
                    content: prompt,
                    timestamp: now,
                ),
            )
            ..add(
                ChatMessage(
                    id: assistantMessageId,
                    role: ChatRole.assistant,
                    content: '',
                    timestamp: now,
                    isStreaming: true,
                ),
            );

        _activeStreamingMessageId = assistantMessageId;
        _streamingSubtitle = '';
        notifyListeners();
    }

    void queueStreamingDelta(String delta) {
        if (delta.isEmpty) return;

        if (_pendingStreamingDelta.isEmpty) {
            _pendingStreamingMessageId = _activeStreamingMessageId;
        }
        _pendingStreamingDelta.write(delta);
        _streamingFlushTimer ??= Timer(
            const Duration(milliseconds: 40),
            flushPendingStreamingText,
        );
    }

    void flushPendingStreamingText() {
        _streamingFlushTimer?.cancel();
        _streamingFlushTimer = null;
        if (_pendingStreamingDelta.isEmpty) return;

        final delta = _pendingStreamingDelta.toString();
        final messageId = _pendingStreamingMessageId;
        _pendingStreamingDelta.clear();
        _pendingStreamingMessageId = null;

        _appendStreamingDelta(delta, messageId: messageId);
        _streamingSubtitle += delta;
        notifyListeners();
    }

    void completeAssistantTurn() {
        flushPendingStreamingText();
        if (_activeStreamingMessageId != null) {
            final index = _messages.indexWhere(
                (message) => message.id == _activeStreamingMessageId,
            );
            if (index != -1) {
                _messages[index] = _messages[index].copyWith(isStreaming: false);
            }
        }
        _activeStreamingMessageId = null;
        _streamingSubtitle = '';
        notifyListeners();
    }

    void finalizeAssistantTurnWithError(String errorMessage) {
        flushPendingStreamingText();
        if (_activeStreamingMessageId == null) return;

        final index = _messages.indexWhere(
            (message) => message.id == _activeStreamingMessageId,
        );
        if (index != -1) {
            final existing = _messages[index];
            _messages[index] = existing.copyWith(
                content: existing.content.isEmpty ? errorMessage : existing.content,
                isStreaming: false,
                isError: true,
            );
        }
        _activeStreamingMessageId = null;
        notifyListeners();
    }

    void addGeneratedImageMarker(String imageId) {
        flushPendingStreamingText();
        if (_activeStreamingMessageId == null) return;

        final index = _messages.indexWhere(
            (message) => message.id == _activeStreamingMessageId,
        );
        if (index == -1) return;

        final marker = '\n[[GALAXY_IMAGE:$imageId]]';
        final existing = _messages[index];
        if (existing.content.contains(marker.trim())) return;

        _messages[index] = existing.copyWith(
            content: existing.content + marker,
        );
        notifyListeners();
    }

    void clearStreamingSubtitle() {
        if (_streamingSubtitle.isEmpty) return;
        _streamingSubtitle = '';
        notifyListeners();
    }

    void _appendStreamingDelta(String delta, {String? messageId}) {
        if (delta.isEmpty) return;

        final targetMessageId = messageId ?? _activeStreamingMessageId;
        if (targetMessageId != null) {
            final index = _messages.indexWhere(
                (message) => message.id == targetMessageId,
            );
            if (index != -1) {
                final existing = _messages[index];
                _messages[index] = existing.copyWith(
                    content: existing.content + delta,
                    isStreaming: true,
                );
                return;
            }
            if (messageId != null) return;
        }

        final now = DateTime.now();
        final newId = 'assistant_${now.microsecondsSinceEpoch}';
        _activeStreamingMessageId = newId;
        _messages.add(
            ChatMessage(
                id: newId,
                role: ChatRole.assistant,
                content: delta,
                timestamp: now,
                isStreaming: true,
            ),
        );
    }

    void _discardPendingStreamingText() {
        _streamingFlushTimer?.cancel();
        _streamingFlushTimer = null;
        _pendingStreamingDelta.clear();
        _pendingStreamingMessageId = null;
    }

    @override
    void dispose() {
        _discardPendingStreamingText();
        super.dispose();
    }
}
