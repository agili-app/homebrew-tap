cask "tinymd-cli" do
  version "0.2.0"

  name "TinyMD CLI"
  desc "A command-line tool for Markdown documents"
  homepage "https://tinymd.agili.app"

  on_macos do
    on_arm do
      sha256 "4841f7fe07bdcff633547fe7ab6d175a748876e69c53c10d1504a84d1d7f7047"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/macos-arm64/TinyMD-0.2.0-macos-arm64.dmg"
    end
    on_intel do
      sha256 "352de8214001bf8ad149a5a08f748a371e74f0dc11c39f5d5fa8e59694adae55"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/macos-x86_64/TinyMD-0.2.0-macos-x86_64.dmg"
    end

    # macOS 15.3 required; Homebrew allows 15.0+, but macOS <15.3 is rejected by LSMinimumSystemVersion on launch.
    depends_on macos: :sequoia

    conflicts_with cask: "tinymd"

    binary "TinyMD.app/Contents/Helpers/tinymd"
  end

  on_linux do
    on_arm do
      sha256 "2f38c5a5ad7a202c40ff39a2b59758845e254f4747ec8e74c4a11f3169be87e8"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/linux-arm64/TinyMD-0.2.0-linux-arm64-cli.tar.gz"
    end
    on_intel do
      sha256 "a98006961f259fd1031c3284ba73971f9abc00ddbd9d0feb6741cb58c0455997"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/linux-x86_64/TinyMD-0.2.0-linux-x86_64-cli.tar.gz"
    end

    binary "tinymd"
  end
end
