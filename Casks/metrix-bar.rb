cask "metrix-bar" do
  version "0.4.0"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "c36528be213347649b991ad38a39cec4ad0a2c55087d3c2909b02d7cfd094ec3"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.0/build-94/macos-arm64/metrix-bar-0.4.0-arm64.dmg"
    end
    on_intel do
      sha256 "e42869cd70a98cade773a6a73b402fa52bdbf97b41ad288943bc6a38191d6b02"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.0/build-94/macos-x86_64/metrix-bar-0.4.0-amd64.dmg"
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
      sha256 "6240191281afff3f92ab59eb3acae0c4f0d4572d537c8ee769875e62e94f26fa"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.0/build-94/linux-arm64/metrix-bar-0.4.0-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "db0789e27ed23238767bf47fef9c23642b63238ad455eb045dbc7b244c7cd45f"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.0/build-94/linux-x86_64/metrix-bar-0.4.0-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
