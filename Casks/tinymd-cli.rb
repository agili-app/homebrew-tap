cask "tinymd-cli" do
  version "0.2.1"

  name "TinyMD CLI"
  desc "A command-line tool for Markdown documents"
  homepage "https://tinymd.agili.app"

  on_macos do
    on_arm do
      sha256 "bd6d1d57681c985809655a5a5d6edaa27aa6d6791be4de140d4bce96841d031b"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/macos-arm64/TinyMD-0.2.1-macos-arm64.dmg"
    end
    on_intel do
      sha256 "977dcb00e9d045df1992027f337782c5a45a85491d5679c7e0e5668d50c77956"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/macos-x86_64/TinyMD-0.2.1-macos-x86_64.dmg"
    end

    # macOS 15.3 required; Homebrew allows 15.0+, but macOS <15.3 is rejected by LSMinimumSystemVersion on launch.
    depends_on macos: :sequoia

    conflicts_with cask: "tinymd"

    binary "TinyMD.app/Contents/Helpers/tinymd"
  end

  on_linux do
    on_arm do
      sha256 "4f89d72aee5a0bf3d02795b65c5d80d32412544022a40dbe0759a5b47a751c98"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/linux-arm64/TinyMD-0.2.1-linux-arm64-cli.tar.gz"
    end
    on_intel do
      sha256 "3b7221de2acda09543d845677bbc9958be77eadccc0e501f91b136f5dd874f83"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/linux-x86_64/TinyMD-0.2.1-linux-x86_64-cli.tar.gz"
    end

    binary "tinymd"
  end
end
