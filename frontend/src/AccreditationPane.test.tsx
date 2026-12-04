import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type AccreditingCourse } from "./api";

vi.mock("./vendor/pcm/components/certificate", async (orig) => ({
  ...(await orig<typeof import("./vendor/pcm/components/certificate")>()),
  renderCertificatePdf: vi.fn(async () => new Uint8Array([37, 80, 68, 70])),
}));

import { AccreditationPane } from "./AccreditationPane";
import { renderCertificatePdf } from "./vendor/pcm/components/certificate";

const COURSES: AccreditingCourse[] = [
  {
    slug: "developer-di-practitioner",
    title: "Developer - DI Practitioner",
    level: 1,
    certificate: {
      title: "Pentaho Data Integration Developer - Practitioner Level",
      topics: ["One"],
      signatory: { name: "Cameron Fortier", title: "President Pentaho" },
    },
  },
  { slug: "analyst-ba-practitioner", title: "Analyst - BA", level: 1, certificate: {} },
];

beforeEach(() => {
  vi.spyOn(api, "accreditingCourses").mockResolvedValue(COURSES);
  // jsdom has neither; the download path only needs them to exist.
  URL.createObjectURL = vi.fn(() => "blob:x");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  // jsdom logs "not implemented" for a 2D context; the pane copes with null.
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.mocked(renderCertificatePdf).mockClear();
});

describe("AccreditationPane", () => {
  it("lists every course that awards one, by its printed title", async () => {
    render(<AccreditationPane />);
    const select = await screen.findByRole("combobox");
    const options = Array.from(select.querySelectorAll("option")).map((o) => o.textContent);
    expect(options).toEqual([
      "Pentaho Data Integration Developer - Practitioner Level",
      "Analyst - BA",
    ]);
    expect(screen.getByText(/Signed by Cameron Fortier/)).toBeInTheDocument();
  });

  it("holds the download until a name is entered, then saves the PDF", async () => {
    render(<AccreditationPane />);
    const button = await screen.findByRole("button", { name: "Download PDF" });
    expect(button).toBeDisabled();
    expect(screen.queryByRole("img")).toBeNull();

    await userEvent.type(screen.getByPlaceholderText("As it should be printed"), "Ada Lovelace");
    expect(
      screen.getByRole("img", { name: /accreditation-ada-lovelace\.pdf/ }),
    ).toBeInTheDocument();
    await userEvent.click(button);

    await waitFor(() => expect(renderCertificatePdf).toHaveBeenCalledTimes(1));
    const fields = vi.mocked(renderCertificatePdf).mock.calls[0][0];
    expect(fields.recipient).toBe("Ada Lovelace");
    expect(fields.signatoryName).toBe("Cameron Fortier");
    expect(await screen.findByText(/has been downloaded/)).toBeInTheDocument();
  });

  it("says so when no course awards one", async () => {
    vi.spyOn(api, "accreditingCourses").mockResolvedValue([]);
    render(<AccreditationPane />);
    expect(
      await screen.findByText(/No course in the Content Manager awards/),
    ).toBeInTheDocument();
  });

  it("never calls it a certificate on screen", async () => {
    const { container } = render(<AccreditationPane />);
    await screen.findByRole("combobox");
    expect(container.textContent!.toLowerCase()).not.toMatch(/certificate\b/);
  });
});
