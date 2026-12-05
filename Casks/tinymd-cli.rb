cask "tinymd-cli" do
  version "0.1.8"

  name "TinyMD CLI"
  desc "A command-line tool for Markdown documents"
  homepage "https://tinymd.app"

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

    conflicts_with cask: "tinymd"

    binary "TinyMD.app/Contents/Helpers/tinymd"
  end

  on_linux do
    on_arm do
      sha256 "429bcb9e6a2a0552af237a4f4116fe0325720c09e0f9df16d55b348b18bc8a76"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/linux-arm64/TinyMD-0.1.8-linux-arm64-cli.tar.gz"
    end
    on_intel do
      sha256 "a6886499e2e32989b2dd82ffb0cef19e18419bf631db9f04e1cf3c5bf0ad4f92"
      url "https://downloads.agili.app/stable/tinymd-app/releases/0.1.8/build-53/linux-x86_64/TinyMD-0.1.8-linux-x86_64-cli.tar.gz"
    end

    binary "tinymd"
  end
end
