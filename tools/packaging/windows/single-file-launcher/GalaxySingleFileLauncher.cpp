# define WIN32_LEAN_AND_MEAN
# define NOMINMAX
# include <windows.h>
# include <bcrypt.h>

# include <array>
# include <cstdint>
# include <filesystem>
# include <fstream>
# include <iomanip>
# include <sstream>
# include <stdexcept>
# include <string>
# include <system_error>
# include <vector>

# pragma comment(lib, "Bcrypt.lib")

using namespace std;

namespace fs = filesystem;

namespace {

    constexpr array<char, 8> kFooterMagic { 'G', 'A', 'L', 'A', 'X', 'Y', '1', 'F' };
    constexpr wchar_t kMainExecutable [] = L"galaxy_installer.exe";
    constexpr wchar_t kBundleFolder   []   = L"GalaxyInstallerBundle";
    constexpr wchar_t kMarkerName     []     = L".galaxy-single-file-bundle";

    # pragma pack(push, 1)
    struct Footer {

        array<char, 8> magic;

        uint64_t archive_size;
    };

    # pragma pack(pop)

    static_assert(sizeof(Footer) == 16);

    void show_error(const wstring& message) {

        MessageBoxW(nullptr, message.c_str(), L"Galaxy Installer", MB_OK | MB_ICONERROR);
    }

    void write_log(const wstring& message) noexcept {

        try {

            const auto path = fs::temp_directory_path() / L"GalaxyInstaller-OneFile.log";

            wofstream log(path, ios::app);

            if (log) log << message << L"\n";

        } catch (...) { }
    }

    string narrow_ascii(const wstring& value) {

        string result;

        result.reserve(value.size());

        for (const wchar_t character : value) {

            if (character > 0x7f) throw runtime_error("The payload digest was not ASCII.");

            result.push_back(static_cast<char>(character));
        }

        return result;
    }

    fs::path local_app_data() {

        array<wchar_t, MAX_PATH + 1> buffer { };

        const DWORD length = GetEnvironmentVariableW(
            L"LOCALAPPDATA", buffer.data(),
            static_cast<DWORD>(buffer.size())
        );

        if (length == 0 || length >= buffer.size()) throw runtime_error("Windows could not locate LocalAppData.");

        return fs::path(buffer.data());
    }

    fs::path current_executable() {

        write_log(L"Reading launcher executable path.");

        vector<wchar_t> buffer(32768);

        const DWORD length = GetModuleFileNameW(
            nullptr, 
            buffer.data(),
            static_cast<DWORD>(buffer.size())
        );

        if (length == 0 || length >= buffer.size()) throw runtime_error("Could not read the single-file executable path.");
        
        const fs::path result(wstring(buffer.data(), length));

        write_log(L"Launcher path read successfully.");

        return result;
    }

    wstring sha256_file(const fs::path& path) {

        BCRYPT_ALG_HANDLE algorithm = nullptr;

        BCRYPT_HASH_HANDLE hash = nullptr;

        DWORD object_size = 0;
        DWORD bytes_written = 0;
        DWORD digest_size = 0;

        vector<unsigned char> object;
        array<unsigned char, 32> digest{};

        if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, nullptr, 0) < 0) {

            throw runtime_error("Could not initialize the Windows SHA-256 provider.");
        }

        try {

            if (BCryptGetProperty(
                algorithm, 
                BCRYPT_OBJECT_LENGTH,
                reinterpret_cast<PUCHAR>(&object_size), 
                sizeof(object_size),
                &bytes_written, 0
            ) < 0 || BCryptGetProperty(
                        algorithm, 
                        BCRYPT_HASH_LENGTH,
                        reinterpret_cast<PUCHAR>(&digest_size), 
                        sizeof(digest_size),
                        &bytes_written, 0
                    ) < 0 || digest_size != digest.size()
            ) throw runtime_error("Could not read the Windows SHA-256 provider settings.");
            
            object.resize(object_size);

            if (BCryptCreateHash(algorithm, &hash, object.data(), object_size, nullptr, 0, 0) < 0) {

                throw runtime_error("Could not create a SHA-256 hash.");
            }

            ifstream input(path, ios::binary);

            if (!input) throw runtime_error("Could not read the embedded payload archive.");

            vector<char> block(1024 * 1024);

            while (input) {

                input.read(block.data(), static_cast<streamsize>(block.size()));

                const auto count = input.gcount();

                if (count > 0 && BCryptHashData(
                    hash,
                    reinterpret_cast<PUCHAR>(block.data()), static_cast<ULONG>(count), 0) < 0
                ) throw runtime_error("Could not hash the embedded payload archive.");
            }

            if (!input.eof() || BCryptFinishHash(hash, digest.data(), digest_size, 0) < 0) {

                throw runtime_error("Could not finish verifying the embedded payload archive.");
            }

        } catch (...) {

            if (hash) BCryptDestroyHash(hash);

            BCryptCloseAlgorithmProvider(algorithm, 0);

            throw;
        }

        BCryptDestroyHash(hash);

        BCryptCloseAlgorithmProvider(algorithm, 0);

        wostringstream result;

        result << hex << setfill(L'0');

        for (const auto byte : digest) result << setw(2) << static_cast<unsigned int>(byte);

        return result.str();
    }

    fs::path copy_embedded_archive(const fs::path& executable) {

        write_log(L"Opening launcher payload footer.");

        ifstream input(executable, ios::binary);

        if (!input) throw runtime_error("Could not open the single-file executable.");

        input.seekg(0, ios::end);

        const auto file_size = input.tellg();

        write_log(L"Launcher file size read.");

        if (file_size < static_cast<streamoff>(sizeof(Footer) + 256)) {

            throw runtime_error("The executable does not contain a bundled release payload.");
        }

        Footer footer{};

        input.seekg(-static_cast<streamoff>(sizeof(Footer)), ios::end);

        input.read(reinterpret_cast<char*>(&footer), sizeof(footer));

        write_log(L"Launcher payload footer read.");
        
        if (!input || footer.magic != kFooterMagic ||

            footer.archive_size > static_cast<uint64_t>(file_size) - sizeof(Footer) - 256) {

            throw runtime_error("The embedded release payload is invalid or damaged.");
        }

        const auto archive_start = static_cast<streamoff>(file_size) -
                                static_cast<streamoff>(sizeof(Footer)) -
                                static_cast<streamoff>(footer.archive_size);

        input.clear();

        input.seekg(archive_start, ios::beg);

        const auto archive_path = fs::temp_directory_path() /
            (L"GalaxyInstallerPayload-" + to_wstring(GetCurrentProcessId()) + L".zip");

        write_log(L"Writing embedded payload to " + archive_path.wstring());

        ofstream output(archive_path, ios::binary | ios::trunc);

        if (!output) throw runtime_error("Could not create the temporary payload archive.");

        vector<char> block(1024 * 1024);

        uint64_t remaining = footer.archive_size;

        while (remaining > 0) {
            
            const auto amount = static_cast<std::streamsize>(
                (remaining < block.size()) ? remaining : block.size()
            );

            input.read(block.data(), amount);

            if (input.gcount() != amount) {

                output.close();

                fs::remove(archive_path);

                throw runtime_error("The embedded release payload is truncated.");
            }

            output.write(block.data(), amount);

            if (!output) {

                output.close();

                fs::remove(archive_path);

                throw runtime_error("Could not copy the embedded release payload.");
            }

            remaining -= static_cast<uint64_t>(amount);
        }

        write_log(L"Embedded payload archive copied.");

        return archive_path;
    }

    void run_powershell_extract(const fs::path& archive, const fs::path& destination) {
        
        SetEnvironmentVariableW(L"GALAXY_ONEFILE_ARCHIVE", archive.c_str());
        SetEnvironmentVariableW(L"GALAXY_ONEFILE_DESTINATION", destination.c_str());

        const auto log_path = fs::temp_directory_path() / L"GalaxyInstaller-OneFile.log";

        SetEnvironmentVariableW(L"GALAXY_ONEFILE_LOG", log_path.c_str());

        wstring command =
            L"powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass "
            L"-Command \"try { Add-Type -AssemblyName System.IO.Compression.FileSystem; "
            L"[System.IO.Compression.ZipFile]::ExtractToDirectory($env:GALAXY_ONEFILE_ARCHIVE, "
            L"$env:GALAXY_ONEFILE_DESTINATION) } catch { [System.IO.File]::AppendAllText(" 
            L"$env:GALAXY_ONEFILE_LOG, $_.Exception.ToString() + [Environment]::NewLine); exit 1 }\"";

        write_log(L"Starting native .NET ZIP extraction through Windows PowerShell.");

        STARTUPINFOW startup { };

        startup.cb = sizeof(startup);

        startup.dwFlags = STARTF_USESHOWWINDOW;

        startup.wShowWindow = SW_HIDE;

        PROCESS_INFORMATION process { };

        if (!CreateProcessW(
                nullptr, 
                command.data(), 
                nullptr, 
                nullptr, 
                FALSE,
                CREATE_NO_WINDOW,
                nullptr, 
                nullptr,
                &startup, 
                &process
            ) 
        ) throw runtime_error("Could not start Windows PowerShell to unpack the payload.");

        CloseHandle(process.hThread);

        WaitForSingleObject(process.hProcess, INFINITE);

        DWORD exit_code = 1;

        GetExitCodeProcess(process.hProcess, &exit_code);

        CloseHandle(process.hProcess);

        if (exit_code != 0) throw runtime_error("Windows could not extract the embedded Flutter release files.");
    }

    fs::path prepare_bundle(const fs::path& archive) {

        write_log(L"Calculating embedded payload hash.");

        const auto digest = sha256_file(archive);

        write_log(L"Payload hash calculated.");
        
        const auto cache_root = local_app_data() / kBundleFolder;
        const auto destination = cache_root / digest;

        fs::create_directories(cache_root);

        const auto marker = destination / kMarkerName;
        const auto main_executable = destination / kMainExecutable;

        if (fs::is_regular_file(marker) && fs::is_regular_file(main_executable)) {

            ifstream existing(marker);
            string stored_hash;
            getline(existing, stored_hash);

            if (stored_hash == narrow_ascii(digest)) return destination;
        }

        error_code error;

        // Extract directly into the final cache folder. Renaming a directory under
        // LocalAppData can be denied by Windows security software and app-container
        // path virtualization even when creating files there is allowed.
        if (fs::exists(destination)) fs::remove_all(destination, error);

        if (error) throw runtime_error("Could not remove an incomplete cached payload.");

        fs::create_directories(destination);

        try {

            run_powershell_extract(archive, destination);

            if (!fs::is_regular_file(destination / kMainExecutable) ||
                !fs::is_regular_file(destination / L"flutter_windows.dll") ||
                !fs::is_directory(destination / L"data")
            ) throw runtime_error("The extracted payload is missing required Flutter files.");
            

            ofstream marker_file(destination / kMarkerName, ios::binary);

            if (!marker_file) throw runtime_error("Could not mark the extracted payload.");

            marker_file << narrow_ascii(digest) << '\n';

            marker_file.close();

        } catch (...) {
            
            error_code ignored;

            fs::remove_all(destination, ignored);

            throw;
        }

        return destination;
    }
}  // namespace

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR, int) {

    fs::path archive;

    try {

        write_log(L"Launcher started.");

        const auto executable = current_executable();

        write_log(L"Launcher path: " + executable.wstring());

        archive = copy_embedded_archive(executable);

        write_log(L"Embedded ZIP copied to temporary storage.");

        const auto bundle = prepare_bundle(archive);
        
        write_log(L"Flutter bundle is ready at " + bundle.wstring());

        std::error_code ignored;
        
        fs::remove(archive, ignored);

        const auto application = bundle / kMainExecutable;

        wstring command = L"\"" + application.wstring() + L"\"";

        STARTUPINFOW startup { };

        startup.cb = sizeof(startup);

        PROCESS_INFORMATION process { };

        if (!CreateProcessW(
                application.c_str(), 
                command.data(), 
                nullptr, 
                nullptr, 
                FALSE, 
                0,
                nullptr,
                bundle.c_str(), 
                &startup, 
                &process
            )
        ) throw runtime_error("Windows could not start the bundled Flutter installer.");
        
        write_log(L"Flutter process created with PID " + to_wstring(process.dwProcessId) + L".");

        const DWORD child_state = WaitForSingleObject(process.hProcess, INFINITE);

        DWORD child_exit = 1;

        GetExitCodeProcess(process.hProcess, &child_exit);

        write_log(L"Flutter installer closed with code " + to_wstring(child_exit) + L".");

        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);

        if (child_state != WAIT_OBJECT_0 || child_exit != 0) throw runtime_error("The bundled Flutter installer did not close normally.");
        
        return 0;

    } catch (const exception& error) {

        write_log(L"Launcher error: " + wstring(error.what(),
                   error.what() + char_traits<char>::length(error.what())));

        if (!archive.empty()) {

            error_code ignored;
            
            fs::remove(archive, ignored);
        }

        const auto message = wstring(error.what(), error.what() + char_traits<char>::length(error.what()));

        show_error(message);

        return 1;
        
    } catch (...) {
        
        if (!archive.empty()) {

            error_code ignored;

            fs::remove(archive, ignored);
        }

        show_error(L"An unexpected error prevented Galaxy Installer from starting.");
        
        return 1;
    }
}
