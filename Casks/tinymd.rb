cask "tinymd" do
  version "0.2.0"

  name "TinyMD"
  desc "A minimal Markdown editor"
  homepage "https://tinymd.agili.app"

  auto_updates true
  conflicts_with cask: "tinymd-app"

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
      sha256 "2b30d21c014b9424e7eec241256c64e1e2b82e08bd3617a834b84727e062c65c"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/linux-arm64/TinyMD-0.2.0-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "b31282e9a6dcbc07b607cd9b46a8a2cad4264e0addf9e5af2a28b48aad764b01"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.2.0/build-57/linux-x86_64/TinyMD-0.2.0-linux-x86_64.tar.gz"
    end

    depends_on cask: "agili-app/tap/tinymd-cli"

    binary "TinyMD", target: "tinymd-app"
  end
end
