cask "metrix-bar" do
  version "0.6.2"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "a7b7ea06c4c28353d99aff79ab7b9223a4afc0e291c9626d21991dab279e123c"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.2/build-188/macos-arm64/metrix-bar-0.6.2-arm64.dmg"
    end
    on_intel do
      sha256 "d7968e5cfcdcedf6606ac9306ea2f7bfc13da7000c8cb554ab96c26125cded6b"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.2/build-188/macos-x86_64/metrix-bar-0.6.2-amd64.dmg"
    end

    depends_on macos: :ventura

    app "Metrix.Bar.app"

    zap trash: [
      "~/Library/Application Support/bar.metrix",
      "~/Library/Caches/bar.metrix",
      "~/Library/Preferences/bar.metrix.plist",
      "~/Library/Saved Application State/bar.metrix.savedState",
    ]
  end

  on_linux do
    on_arm do
      sha256 "9c555a5549d735494bd8918fec214b1382b084348afb8acd5cdb8976d74f1366"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.2/build-188/linux-arm64/metrix-bar-0.6.2-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "cfc124dee36bdaa90f3d2c94c0e74c39648a8b8dd1f432112ac6c040db52e22c"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.2/build-188/linux-x86_64/metrix-bar-0.6.2-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
