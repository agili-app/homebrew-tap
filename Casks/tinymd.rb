cask "tinymd" do
  version "0.2.2"

  name "TinyMD"
  desc "A minimal Markdown editor"
  homepage "https://tinymd.agili.app"

  auto_updates true
  conflicts_with cask: "tinymd-app"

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

    conflicts_with cask: "tinymd-cli"

    app "TinyMD.app"
    binary "#{appdir}/TinyMD.app/Contents/Helpers/tinymd"

    zap trash: [
      "~/Library/Application Support/app.agili.tinymd",
      "~/Library/Caches/app.agili.tinymd",
      "~/Library/Preferences/app.agili.tinymd.plist",
      "~/Library/Saved Application State/app.agili.tinymd.savedState",
    ]
  end

  on_linux do
    on_arm do
      sha256 "7ab47c7cda8ef78ef804755502dafc69eaebb3dbce010da5847c467692fc5204"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/linux-arm64/TinyMD-0.2.2-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "c453a53ff2ba32f615e6ef797a9b939f3e719dd46bbe4c04bdce5695b644a42d"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.2/build-68/linux-x86_64/TinyMD-0.2.2-linux-x86_64.tar.gz"
    end

    depends_on cask: "agili-app/tap/tinymd-cli"

    binary "TinyMD", target: "tinymd-app"
  end
end
