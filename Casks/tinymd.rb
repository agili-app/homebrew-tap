cask "tinymd" do
  version "0.2.1"

  name "TinyMD"
  desc "A minimal Markdown editor"
  homepage "https://tinymd.agili.app"

  auto_updates true
  conflicts_with cask: "tinymd-app"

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
      sha256 "1ce298fc5254cebd2ab6ab9546c7b1792d6198efeb4fb6ce52f42ba4399d4241"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/linux-arm64/TinyMD-0.2.1-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "6ef56cbcb10a5469435bd705c0f4cb38d4103cdc8af4b885514ac003ccef703a"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.1/build-59/linux-x86_64/TinyMD-0.2.1-linux-x86_64.tar.gz"
    end

    depends_on cask: "agili-app/tap/tinymd-cli"

    binary "TinyMD", target: "tinymd-app"
  end
end
