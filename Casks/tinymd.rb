cask "tinymd" do
  version "0.1.8"

  name "TinyMD"
  desc "A minimal Markdown editor"
  homepage "https://tinymd.app"

  auto_updates true
  conflicts_with cask: "tinymd-app"

  on_macos do
    on_arm do
      sha256 "24370415eb88a34c28bb57cf51c83db259698c02e1583ad863e9fa77a823bec3"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/macos-arm64/TinyMD-0.1.8-macos-arm64.dmg"
    end
    on_intel do
      sha256 "29970e2883f12e937ff46092f578c24ba3779aa0de27dc31075c871e44cd09a5"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/macos-x86_64/TinyMD-0.1.8-macos-x86_64.dmg"
    end

    # macOS 15.3 required; Homebrew allows 15.0+, but macOS <15.3 is rejected by LSMinimumSystemVersion on launch.
    depends_on macos: :sequoia

    conflicts_with cask: "tinymd-cli"

    app "TinyMD.app"
    binary "#{appdir}/TinyMD.app/Contents/Helpers/tinymd"

    zap trash: [
      "~/Library/Application Support/app.tinymd.TinyMD",
      "~/Library/Caches/app.tinymd.TinyMD",
      "~/Library/Preferences/app.tinymd.TinyMD.plist",
      "~/Library/Saved Application State/app.tinymd.TinyMD.savedState",
    ]
  end

  on_linux do
    on_arm do
      sha256 "5f1008f556d6fb42aa8225083dd83b9ec6769ef052d3e8612418781cb9d43f9d"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/linux-arm64/TinyMD-0.1.8-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "6caeabdeb9c4c249dfb266e17d56b864f0682f33a7ff92dcb86be689cb8a6845"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/linux-x86_64/TinyMD-0.1.8-linux-x86_64.tar.gz"
    end

    depends_on cask: "agili-app/tap/tinymd-cli"

    binary "TinyMD", target: "tinymd-app"
  end
end
