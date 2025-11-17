# CLAUDE.md - AI Assistant Guide for OpenAI Assistants

## Project Overview

This repository contains a **Streamlit-based web application** that provides a user-friendly interface for interacting with OpenAI's Assistants API. The application allows users to create, manage, and interact with custom AI assistants with capabilities including:

- **Retrieval**: Knowledge base search from uploaded files
- **Code Interpreter**: Execute Python code and generate visualizations
- **Voice Recognition**: Transcribe audio input using Whisper API
- **File Management**: Upload, download, and manage files
- **Thread Management**: Maintain conversation history across sessions

**Author**: T.-W. Yoon (January 2024)
**Framework**: Streamlit
**Primary Language**: Python
**Deployment**: https://assistants.streamlit.app/

---

## Repository Structure

```
OpenAI_Assistants/
├── OpenAI_assistants.py    # Main application file (1,027 lines)
├── requirements.txt         # Python dependencies
├── config.toml             # Streamlit theme configuration
├── README.md               # User-facing documentation
├── LICENSE.md              # License information
├── .gitignore              # Git ignore patterns
├── .devcontainer/          # Dev Container configuration
│   └── devcontainer.json   # VS Code devcontainer setup
└── files/                  # Static assets
    └── Streamlit_Assistants_App.png
```

---

## Core Architecture

### Single-File Design
The entire application logic is contained in **`OpenAI_assistants.py`**. This monolithic design is intentional for a Streamlit app and simplifies deployment.

### Key Architectural Patterns

1. **Session State Management**: Heavy use of `st.session_state` for maintaining application state across reruns
2. **Pickle-based Persistence**: Thread information stored in hashed pickle files
3. **API-Centric Design**: Direct integration with OpenAI API (no local models)
4. **Streamlit Reactive Model**: UI updates trigger full script reruns

---

## Dependencies

### Python Packages (`requirements.txt`)
```
openai                      # OpenAI API client
streamlit                   # Web framework
requests                    # HTTP library for API validation
audio_recorder_streamlit    # Voice input component
```

### Additional Dependencies (Inferred from code)
- `pickle` (stdlib): Thread data serialization
- `hashlib` (stdlib): API key hashing for file paths
- `time` (stdlib): Polling and delays
- `os` (stdlib): File system operations
- `PIL` (Pillow): Image display and processing
- `io.BytesIO` (stdlib): In-memory file handling

---

## Development Setup

### Dev Container Configuration
The project includes a **VS Code Dev Container** setup:

- **Base Image**: `mcr.microsoft.com/devcontainers/python:1-3.11-bullseye`
- **Python Version**: 3.11
- **VS Code Extensions**:
  - `ms-python.python` (Python support)
  - `ms-python.vscode-pylance` (Type checking & IntelliSense)

### Setup Commands
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run OpenAI_assistants.py
```

### Dev Container Auto-Commands
- **updateContentCommand**: Installs requirements and Streamlit
- **postAttachCommand**: Auto-starts Streamlit on port 8501
- **Port Forwarding**: Port 8501 with auto-preview

---

## Code Conventions & Patterns

### Naming Conventions
- **Functions**: `snake_case` (e.g., `run_thread`, `check_api_key`)
- **Classes**: `PascalCase` (e.g., `NamedBytesIO`)
- **Constants**: Not extensively used; configuration stored in session state
- **Session State Keys**: `snake_case` (e.g., `thread_index`, `openai_api_key`)

### Session State Variables
Critical session state variables to be aware of:

| Variable | Type | Purpose |
|----------|------|---------|
| `client` | `OpenAI` | Authenticated OpenAI client instance |
| `openai_api_key` | `str` | User's API key |
| `threads_list` | `list[dict]` | List of thread metadata `{id, name, file_ids}` |
| `thread_index` | `int` | Currently selected thread index |
| `thread_names` | `list[str]` | Display names for thread selector |
| `assistants_name_id` | `list[tuple]` | List of `(name, id)` tuples |
| `run_assistants` | `bool` | Toggle between run/manage modes |
| `file_ids` | `list[str]` | File IDs for current message |
| `uploader_key` | `int` | Forces file uploader reset |
| `thread_info_pickle` | `str` | Path to pickle file for thread persistence |

### Error Handling Pattern
```python
try:
    # OpenAI API call
    result = st.session_state.client.some_method(...)
except APIError as e:
    st.error(f"An error occurred: {e}", icon="🚨")
    return None  # Graceful degradation
```

### File Handling Pattern
Uses custom `NamedBytesIO` class to add a `name` attribute to `BytesIO` objects, required by OpenAI's file upload API:

```python
class NamedBytesIO(BytesIO):
    def __init__(self, buffer, name: str):
        super().__init__(buffer)
        self.name = name
```

---

## Key Functions & Workflows

### 1. Authentication & API Key Validation
**Function**: `check_api_key(api_key)` (lines 29-41)
- Validates API key by calling OpenAI's `/v1/engines` endpoint
- Returns `True` if status code is 200
- Called before initializing the OpenAI client

### 2. Thread Execution
**Function**: `run_thread(model, assistant_id, thread_id, query, file_ids)` (lines 44-96)
- Creates user message in thread
- Creates and monitors a Run object
- Polls every 1 second until status is `completed`, `failed`, or `expired`
- Returns list of assistant message objects
- **Critical**: Uses blocking spinner with `while run.status != "completed"`

### 3. Citation Processing
**Function**: `process_citations(content)` (lines 99-137)
- Extracts file citations and file paths from message annotations
- Replaces citation text with footnote markers `[1]`, `[2]`, etc.
- Returns: `(content.value, citations, cited_files, annotation_files)`
- Handles `file_citation` and `file_path` annotation types

### 4. Thread Persistence
**Functions**:
- `save_thread_info_file()` (lines 309-317): Pickles `threads_list` to file
- `load_thread_info_file()` (lines 320-330): Loads from pickle
- `get_file_path(number, length=20)` (lines 140-148): Creates hashed filename

**Persistence Model**:
```python
threads_list = [
    {
        "id": "thread_abc123",
        "name": "Discussion about Python",
        "file_ids": ["file_xyz789", ...]
    },
    ...
]
```

### 5. File Management
**Function**: `delete_file(file_id)` (lines 361-390)
- Removes file associations from all assistants
- Deletes file from OpenAI storage
- Silent error handling (commented-out error messages)

**Function**: `upload_files(type=None)` (lines 416-447)
- Uses Streamlit's `file_uploader` with session state key
- Uploads to OpenAI with `purpose="assistants"`
- Returns list of uploaded file IDs

### 6. Assistant Management
**Function**: `update_assistant(assistant_id)` (lines 614-720)
- Dual-mode: Create new (if `assistant_id is None`) or modify existing
- Uses Streamlit form with submit/back buttons
- Supports tools: `retrieval`, `code_interpreter`
- **Note**: Function calling mentioned as future feature (line 674)

### 7. Voice Input
**Function**: `read_audio(audio_bytes)` (lines 541-557)
- Converts audio bytes to text using Whisper API
- Creates temporary `NamedBytesIO` with dummy name `"recorded_audio.wav"`
- Stores result in `st.session_state.text_from_audio`

### 8. LaTeX Equation Display
**Function**: `display_text_with_equations(text)` (lines 178-186)
- Converts LaTeX delimiters: `\(` → `$`, `\[` → `$$`
- Renders with `st.markdown()`

---

## Important Workflows

### Conversation Flow
1. User enters query or speaks into microphone
2. `run_assistant()` calls `run_thread()` with query and file IDs
3. `run_thread()` creates message, creates run, polls until completion
4. `show_messages()` displays response with citations and files
5. If thread name is "No name yet", `name_thread()` generates summary

### Thread Naming
1. After first user message, `name_thread()` is called (lines 275-306)
2. Extracts first user query from thread messages
3. Uses `gpt-3.5-turbo` to generate 40-character summary
4. Falls back to truncated query if API call fails

### File Upload & Association
1. User uploads files via `upload_files()`
2. Files uploaded to OpenAI storage with `purpose="assistants"`
3. File IDs stored in `st.session_state.file_ids`
4. When message sent, file IDs attached to message
5. File IDs appended to thread's `file_ids` list for tracking

---

## Critical Implementation Details

### 1. Polling vs. Streaming
- **Current**: Blocking poll with 1-second intervals
- **Limitation**: No streaming responses; user must wait for full completion
- **Location**: `run_thread()` lines 76-84

### 2. File Association Tracking
Files are tracked at **two levels**:
1. **Message-level**: Files attached to specific messages
2. **Thread-level**: Aggregate list in `threads_list[thread_index]["file_ids"]`

When a thread is deleted, all associated files are deleted (lines 400-405).

### 3. API Key Hashing
- API keys are hashed with SHA256 to generate unique pickle filenames
- Ensures thread data is isolated per user
- Hash length: 20 characters (line 146)

### 4. Duplicate Name Handling
**Function**: `make_unique_names(list_of_names)` (lines 450-463)
- Appends `(2)`, `(3)`, etc. to duplicate names
- Used for assistant names and file names

### 5. Image Display
- Generated images retrieved via `client.files.with_raw_response.retrieve_content(file_id)`
- Displayed with PIL and `st.image()`
- Image file IDs automatically added to thread's file list

---

## Security Considerations

### API Key Handling
- Two modes: "Your key" or "My key" (stored in Streamlit secrets)
- User keys stored in session state (cleared on browser refresh)
- PIN-protected access for shared key mode
- **Risk**: API keys in memory during session

### File Uploads
- No file type validation by default
- OpenAI API handles file validation server-side
- Potential for malicious file uploads (mitigated by OpenAI sandboxing)

### Thread Data
- Thread data persists in local pickle files
- File path based on hashed API key (not encrypted)
- **Risk**: Pickle files readable if filesystem is compromised

---

## Models & API Versions

### Supported Models (as of Jan 2024)
- `gpt-3.5-turbo-0125` (default)
- `gpt-4-0125-preview`

### API Endpoints Used
- `beta.assistants.*` - Assistant CRUD operations
- `beta.threads.*` - Thread management
- `beta.threads.messages.*` - Message operations
- `beta.threads.runs.*` - Run execution
- `files.*` - File upload/download/delete
- `audio.transcriptions.create` - Whisper transcription
- `chat.completions.create` - Thread naming with gpt-3.5-turbo

---

## Streamlit-Specific Patterns

### Rerun Triggers
Common patterns that trigger `st.rerun()`:
- Button callbacks after state changes
- Thread creation/deletion
- Assistant creation/modification
- Thread expiration detected
- Voice input completion

### Form Handling
Forms use two submit buttons:
1. **Submit**: Perform action and rerun
2. **Back**: Cancel and return to previous view

### Sidebar Structure
```
API Key Selection
Models (radio)
Assistants (selectbox)
  - Run/Manage toggle
Threads (selectbox)
Previous Messages (radio)
Action Buttons
  - Create new thread
  - Delete this thread
  - Refresh screen
```

---

## Common Pitfalls & Gotchas

### 1. Session State Initialization
All session state variables must be initialized before use. Pattern:
```python
if "variable_name" not in st.session_state:
    st.session_state.variable_name = default_value
```

### 2. File Uploader Key Management
- File uploader doesn't clear automatically after submission
- `uploader_key` incremented to force reset (lines 783, 894)
- **Critical**: Must use `key=st.session_state.uploader_key`

### 3. Thread Deletion Cascade
Deleting a thread also deletes all associated files (lines 400-405). This is **destructive** and cannot be undone.

### 4. Assistant File Associations
Files must be disassociated from assistants before deletion (lines 372-384). The code iterates through all assistants to find associations.

### 5. Annotation File Tracking
Files generated by assistants (via `file_path` annotations) are automatically tracked and added to thread's `file_ids` list (line 244).

---

## Best Practices for AI Assistants

### When Modifying This Codebase

1. **Preserve Session State Keys**: Changing key names breaks thread persistence
2. **Test API Error Handling**: Many errors are silently caught with `pass`
3. **Understand Pickle Format**: Changes to `threads_list` structure break existing pickles
4. **Respect Streamlit Lifecycle**: Avoid global state; use session state
5. **Test Thread Expiration**: OpenAI deletes inactive threads after 60 days

### Adding New Features

1. **New Session State Variables**: Initialize in `openai_assistants()` (lines 878-919)
2. **New API Calls**: Wrap in `try/except APIError` blocks
3. **New File Types**: Update `upload_files()` type parameter
4. **New Tools**: Add to `tool_options` list (line 675)

### Code Navigation Tips

- **Main entry point**: `openai_assistants()` at line 816
- **UI logic split**: `run_assistant()` vs. `manage_assistant()`
- **Message rendering**: `show_messages()` at line 206
- **File operations**: Lines 361-497
- **Assistant operations**: Lines 499-737

### Testing Considerations

1. **API Key Required**: No mock mode; needs valid OpenAI key
2. **State Persistence**: Test with multiple API keys (different pickle files)
3. **Thread Expiration**: Cannot easily test 60-day expiration
4. **File Cleanup**: Verify files deleted when threads/assistants removed
5. **Concurrent Usage**: Session state is per-browser-tab, not globally shared

---

## Configuration Files

### `config.toml`
```toml
[theme]
base = "light"
```
Sets Streamlit theme to light mode. Can be extended with custom colors.

### `.gitignore`
Excludes:
- `*.py[cod]` - Compiled Python files
- `__pycache__/` - Python cache
- `.streamlit/` - Streamlit config (contains secrets)
- `local/` - Local development files
- `.DS_Store` - macOS metadata

### `.devcontainer/devcontainer.json`
Key settings:
- Auto-installs requirements on container creation
- Auto-starts Streamlit server on port 8501
- Opens README.md and OpenAI_assistants.py on startup
- Configures CORS and XSRF for development

---

## Deployment Notes

### Streamlit Cloud Deployment
- Requires `requirements.txt` in repository root
- Secrets managed via Streamlit Cloud UI
- Environment variable: `openai_api_key` (for "My key" mode)
- Environment variable: `user_PIN` (for password protection)

### Local Deployment
```bash
# Standard run
streamlit run OpenAI_assistants.py

# Dev Container run (auto-configured)
# CORS disabled for preview embedding
streamlit run OpenAI_assistants.py \
  --server.enableCORS false \
  --server.enableXsrfProtection false
```

---

## Future Enhancements (Mentioned in Code)

1. **Function Calling**: Line 674 notes it "will be supported later"
2. **Streaming Responses**: Currently uses blocking polling
3. **Custom File Type Validation**: Currently accepts all types
4. **Better Error Messages**: Many errors silently caught

---

## Version Information

- **Created**: January 2024
- **OpenAI API**: Beta Assistants API (endpoints subject to change)
- **Python**: 3.11+ (based on devcontainer)
- **Streamlit**: Version not pinned in requirements.txt

---

## Related Projects (by Author)

- ChatGPT (RAG) & DALL·E: https://chatgpt-dalle.streamlit.app/
- TWY's Playground: https://twy-playground.streamlit.app/
- Differential Equations: https://diff-eqn.streamlit.app/

---

## Quick Reference: Function Index

| Function | Lines | Purpose |
|----------|-------|---------|
| `check_api_key` | 29-41 | Validate OpenAI API key |
| `run_thread` | 44-96 | Execute assistant conversation |
| `process_citations` | 99-137 | Extract and format citations |
| `get_file_path` | 140-148 | Generate hashed pickle filename |
| `get_file_name_from_id` | 151-161 | Retrieve filename from file ID |
| `thread_exists` | 164-175 | Check if thread is still valid |
| `display_text_with_equations` | 178-186 | Render LaTeX equations |
| `show_image` | 189-196 | Display image from file ID |
| `show_messages` | 206-252 | Render message list with UI |
| `show_thread_messages` | 255-272 | Display N recent messages |
| `name_thread` | 275-306 | Auto-generate thread name |
| `save_thread_info_file` | 309-317 | Persist threads to pickle |
| `load_thread_info_file` | 320-330 | Load threads from pickle |
| `update_threads_info` | 333-342 | Sync and save thread state |
| `create_new_thread` | 345-358 | Create thread and update state |
| `delete_file` | 361-390 | Remove file from OpenAI |
| `delete_thread` | 393-413 | Remove thread and files |
| `upload_files` | 416-447 | Upload files to OpenAI |
| `make_unique_names` | 450-463 | Deduplicate name list |
| `show_files` | 466-496 | Display file management UI |
| `set_assistants_list` | 499-514 | Refresh assistant list |
| `delete_assistant` | 517-533 | Remove assistant and files |
| `read_audio` | 541-557 | Transcribe audio with Whisper |
| `show_assistant` | 560-611 | Display assistant details |
| `update_assistant` | 614-720 | Create/modify assistant |
| `manage_assistant` | 723-736 | Assistant management router |
| `run_assistant` | 739-813 | Main conversation UI |
| `openai_assistants` | 816-1023 | Main application entry point |

---

## Summary for AI Assistants

When working with this codebase:

1. **This is a Streamlit app** - understand the reactive rerun model
2. **Session state is critical** - always check existing keys before modifying
3. **OpenAI API is the backbone** - all data lives on OpenAI servers (except pickle files)
4. **Error handling is permissive** - many errors are caught and ignored
5. **File management is complex** - files are tracked in multiple places
6. **Thread persistence uses pickle** - modifying the data structure requires migration
7. **No local AI** - requires internet and valid API key
8. **Dev Container ready** - optimized for GitHub Codespaces/VS Code

**Key Principle**: This is a **thin UI layer** over the OpenAI Assistants API. Most business logic lives on OpenAI's servers; this code handles presentation, state management, and user interaction.
