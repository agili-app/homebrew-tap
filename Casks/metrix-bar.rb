cask "metrix-bar" do
  version "0.5.0"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "94180f346451ef6542940f28ab8975e1b339f666343d6b069498844266013687"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.0/build-132/macos-arm64/metrix-bar-0.5.0-arm64.dmg"
    end
    on_intel do
      sha256 "3bb4c73a2fe236c9582e47d38c85157a6a08dc869215d956a76903a512e671dc"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.0/build-132/macos-x86_64/metrix-bar-0.5.0-amd64.dmg"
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
      sha256 "e8afefb53017a6808855892b20b529269bf4e21bd0b4bdd5f2a7f5cab50c0bc5"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.0/build-132/linux-arm64/metrix-bar-0.5.0-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "a54ab53b855d71f0f63d0b3edab2b5d1b363882c0829c7d7f73c000971700f81"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.0/build-132/linux-x86_64/metrix-bar-0.5.0-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
