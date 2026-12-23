# include "../helper.h"

# include <openssl/evp.h>

# include <filesystem>
# include <fstream>
# include <iomanip>
# include <iostream>
# include <memory>
# include <sstream>
# include <string>
# include <vector>


using namespace std;

namespace fs = filesystem;

using namespace fs;

using PKey = unique_ptr<EVP_PKEY, decltype(&EVP_PKEY_free)>;

namespace {

    string to_hex(const unsigned char* data, size_t size) {

        ostringstream output;

        output << hex << setfill('0');

        for (size_t index = 0; index < size; ++index) output << setw(2) << static_cast<unsigned int>(data[index]);

        return output.str();
    }

    bool save_file(const path& path, const string& content) {

        ofstream file(path, ios::binary | ios::out);

        if (!file) return false;

        file << content << '\n';

        file.flush();

        return file.good();
    }

    void print_usage() {
        cout << "\n  " << style("USAGE", "\033[1;37m") << "\n"
             << "    generate_sha256 [--output-dir <directory>] [--help]\n\n"
             << "  " << style("OUTPUT", "\033[1;37m") << "\n"
             << "    Writes galaxy_private.key and galaxy_public.key.\n"
             << "    Existing key files are never overwritten.\n";
    }
} 

int main(int argc, char** argv) {

    configure_terminal_encoding();

    print_banner();

    path output_directory = current_path();

    for (int index = 1; index < argc; ++index) {

        const string argument = argv[index];

        if (argument == "--help" || argument == "-h") {

            print_usage();

            return 0;
        }

        if (argument == "--output-dir" && index + 1 < argc) {

            output_directory = argv[++index];

            if (output_directory.empty() ||

                output_directory.string().rfind("--", 0) == 0) {

                print_error("--output-dir requires a destination directory.");

                print_usage();

                return 2;
            }
            continue;
        }

        if (argument.rfind("--output-dir=", 0) == 0 && argument.size() > 13) {

            output_directory = argument.substr(13);

            continue;
        }

        print_error("Unknown or incomplete option: " + argument);

        print_usage();

        return 2;
    }

    output_directory = absolute(output_directory).lexically_normal();

    const path private_path = output_directory / "galaxy_private.key";
    const path public_path = output_directory / "galaxy_public.key";

    print_step("Release signing key setup", output_directory.string());
    
    if (exists(private_path) || exists(public_path)) {

        print_error("An existing key file was found. Nothing was overwritten.");

        return 1;
    }

    error_code directory_error;

    create_directories(output_directory, directory_error);

    if (directory_error) {

        print_error("Could not create the output directory: " + directory_error.message());

        return 1;
    }

    PKey key(EVP_PKEY_Q_keygen(nullptr, nullptr, "ED25519"), EVP_PKEY_free);

    if (!key) {

        print_error("OpenSSL could not generate an Ed25519 key pair.");

        return 1;
    }

    vector<unsigned char> private_key(32);
    vector<unsigned char> public_key(32);

    size_t private_size = private_key.size();
    size_t public_size = public_key.size();

    if (EVP_PKEY_get_raw_private_key(
            key.get(), private_key.data(), &private_size) != 1 ||
        EVP_PKEY_get_raw_public_key(
            key.get(), public_key.data(), &public_size) != 1) {
        print_error("OpenSSL could not export the generated key pair.");
        return 1;
    }

    if (!save_file(public_path, to_hex(public_key.data(), public_size))) {

        print_error("Could not write the public key file.");

        return 1;

    }
    if (!save_file(private_path, to_hex(private_key.data(), private_size))) {

        error_code ignored;

        remove(public_path, ignored);
        remove(private_path, ignored);
        print_error("Could not write the private key file.");

        return 1;
    }

# ifndef _WIN32

    error_code permission_error;

    permissions(
        private_path,
        perms::owner_read | perms::owner_write,
        perm_options::replace,
        permission_error
    );

    if (permission_error) {

        error_code ignored;

        remove(public_path, ignored);
        remove(private_path, ignored);

        print_error("Could not restrict private-key file permissions.");
        
        return 1;
    }
# endif

    print_success("Ed25519 release key pair generated.");

    cout << "\n  " << style("PUBLIC KEY", "\033[1;96m") << "  "
         << public_path.string() << "\n"
         << "  " << style("PRIVATE KEY", "\033[1;93m") << " "
         << private_path.string() << "\n\n"
         << style("  Keep the private key outside the repository.", "\033[90m")
         << "\n";

    return 0;
}
