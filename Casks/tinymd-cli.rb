cask "tinymd-cli" do
  version "0.2.2"

  name "TinyMD CLI"
  desc "A command-line tool for Markdown documents"
  homepage "https://tinymd.agili.app"

  on_macos do
    on_arm do
      sha256 "4a75da773a27712307eb4b8f99a2d135a84470155acf36305a29c60203329f2e"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/macos-arm64/TinyMD-0.2.2-macos-arm64.dmg"
    end
    on_intel do
      sha256 "0f14da85af749efebf6e557137d6f82b33e3b4102bcf772310934f0a4088df3e"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/macos-x86_64/TinyMD-0.2.2-macos-x86_64.dmg"
    end

    # macOS 15.3 required; Homebrew allows 15.0+, but macOS <15.3 is rejected by LSMinimumSystemVersion on launch.
    depends_on macos: :sequoia

    conflicts_with cask: "tinymd"

    binary "TinyMD.app/Contents/Helpers/tinymd"
  end

  on_linux do
    on_arm do
      sha256 "66ea11d0c8b6643f1c326e1ee8c647d882839a6efb07f741ee6f2c166e795412"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/linux-arm64/TinyMD-0.2.2-linux-arm64-cli.tar.gz"
    end
    on_intel do
      sha256 "45ed1f6a62fa75f51d92dc6bbcf9e0d59a417a33e095550bccf2ba6791494501"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/linux-x86_64/TinyMD-0.2.2-linux-x86_64-cli.tar.gz"
    end

    binary "tinymd"
  end
end
