class Subway < Formula
  desc "Open URLs from a remote SSH host in the local browser"
  homepage "https://github.com/joemiller/subway"
  url "https://github.com/joemiller/subway/archive/refs/tags/v1.0.0.tar.gz"
  sha256 "369ebcb61b13c735cc8062e52175e9e6155e2b02cd32e14df83ebd7a57cbef44"
  license "MIT"

  depends_on "go" => :build
  depends_on :macos

  def install
    system "go", "build", *std_go_args(ldflags: "-s -w -X main.version=#{version}")
  end

  service do
    run opt_bin/"subway"
    keep_alive true
    log_path var/"log/subway.log"
    error_log_path var/"log/subway.log"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/subway --version")
  end
end
