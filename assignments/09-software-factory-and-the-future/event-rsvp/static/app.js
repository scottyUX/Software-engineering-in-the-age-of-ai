(() => {
  "use strict";

  const EMAIL_REGEX =
    /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/;

  function isValidEmail(email) {
    if (!email || email.length > 254 || email.includes("..") || !EMAIL_REGEX.test(email)) {
      return false;
    }
    const [local, domain] = email.split("@");
    if (!local || !domain || local.startsWith(".") || local.endsWith(".")) {
      return false;
    }
    const labels = domain.split(".");
    return (
      labels[labels.length - 1].length >= 2 &&
      labels.every((lbl) => lbl && !lbl.startsWith("-") && !lbl.endsWith("-"))
    );
  }

  const state = {
    events: [],
    currentEvent: null,
    filter: "all",
    search: "",
    rsvpFilter: "all",
    pendingDelete: null,
  };

  // DOM References
  const listView = document.getElementById("list-view");
  const detailView = document.getElementById("detail-view");
  const navEventsBtn = document.getElementById("nav-events-btn");
  const openCreateBtn = document.getElementById("open-create-btn");
  const emptyCreateBtn = document.getElementById("empty-create-btn");
  const brandLink = document.getElementById("brand-link");

  const overallStats = document.getElementById("overall-stats");
  const searchInput = document.getElementById("search-input");
  const filterPills = document.querySelectorAll(".filter-pill");
  const eventsGrid = document.getElementById("events-grid");
  const eventsEmpty = document.getElementById("events-empty");
  const eventsEmptyText = document.getElementById("events-empty-text");

  // Detail View DOM
  const backToListBtn = document.getElementById("back-to-list-btn");
  const detailEditBtn = document.getElementById("detail-edit-btn");
  const detailDeleteBtn = document.getElementById("detail-delete-btn");
  const detailStatusBadge = document.getElementById("detail-status-badge");
  const detailDatetimePill = document.getElementById("detail-datetime-pill");
  const detailTitle = document.getElementById("detail-title");
  const detailLocation = document.getElementById("detail-location");
  const detailDescription = document.getElementById("detail-description");
  const detailCapacityText = document.getElementById("detail-capacity-text");
  const detailSpotsText = document.getElementById("detail-spots-text");
  const detailProgressFill = document.getElementById("detail-progress-fill");

  const attendeesSummary = document.getElementById("attendees-summary");
  const rsvpFilterButtons = document.querySelectorAll(".rsvp-filter");
  const attendeesList = document.getElementById("attendees-list");
  const attendeesEmpty = document.getElementById("attendees-empty");

  // RSVP Form DOM
  const rsvpForm = document.getElementById("rsvp-form");
  const rsvpFullBanner = document.getElementById("rsvp-full-banner");
  const rsvpFormAlert = document.getElementById("rsvp-form-alert");
  const rsvpNameInput = document.getElementById("rsvp-name");
  const rsvpEmailInput = document.getElementById("rsvp-email");
  const rsvpYesRadio = document.getElementById("rsvp-status-yes");
  const rsvpNoRadio = document.getElementById("rsvp-status-no");
  const choiceYesLabel = document.getElementById("choice-yes-label");
  const choiceNoLabel = document.getElementById("choice-no-label");
  const choiceYesSub = document.getElementById("choice-yes-sub");
  const rsvpSubmitBtn = document.getElementById("rsvp-submit-btn");

  // Event Modal DOM
  const eventModal = document.getElementById("event-modal");
  const eventModalTitle = document.getElementById("event-modal-title");
  const closeEventModalBtn = document.getElementById("close-event-modal");
  const cancelEventModalBtn = document.getElementById("cancel-event-modal");
  const eventForm = document.getElementById("event-form");
  const eventFormAlert = document.getElementById("event-form-alert");
  const eventIdInput = document.getElementById("event-id");
  const eventTitleInput = document.getElementById("event-title");
  const eventDatetimeInput = document.getElementById("event-datetime");
  const eventCapacityInput = document.getElementById("event-capacity");
  const eventLocationInput = document.getElementById("event-location");
  const eventDescriptionInput = document.getElementById("event-description");
  const saveEventBtn = document.getElementById("save-event-btn");

  // Delete Modal DOM
  const deleteModal = document.getElementById("delete-modal");
  const deleteModalTitle = document.getElementById("delete-modal-title");
  const deleteModalBody = document.getElementById("delete-modal-body");
  const closeDeleteModalBtn = document.getElementById("close-delete-modal");
  const cancelDeleteModalBtn = document.getElementById("cancel-delete-modal");
  const confirmDeleteBtn = document.getElementById("confirm-delete-btn");

  const toastContainer = document.getElementById("toast-container");

  // Helpers
  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDateTime(isoString) {
    if (!isoString) return "";
    const parsed = new Date(isoString);
    if (Number.isNaN(parsed.getTime())) return isoString;
    return parsed.toLocaleString(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }

  function toDatetimeLocalValue(isoString) {
    if (!isoString) return "";
    return isoString.slice(0, 16);
  }

  function defaultDatetimeLocalValue() {
    const dt = new Date(Date.now() + 3 * 24 * 60 * 60 * 1000);
    dt.setMinutes(0, 0, 0);
    const pad = (n) => String(n).padStart(2, "0");
    return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
  }

  function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3500);
  }

  async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });

    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await response.json();
    }

    if (!response.ok) {
      const error = new Error((data && data.detail) || "Something went wrong.");
      error.status = response.status;
      error.errors = (data && data.errors) || {};
      throw error;
    }

    return data;
  }

  // Navigation & Routing
  function navigateTo(hash) {
    if (window.location.hash === hash) {
      handleRoute();
    } else {
      window.location.hash = hash;
    }
  }

  async function handleRoute() {
    const hash = window.location.hash || "#events";
    const match = hash.match(/^#event\/(\d+)$/);

    if (match) {
      const eventId = Number(match[1]);
      await openEventDetail(eventId);
    } else {
      showListView();
      await loadEvents();
    }
  }

  function showListView() {
    state.currentEvent = null;
    detailView.classList.add("hidden");
    listView.classList.remove("hidden");
    navEventsBtn.classList.add("hidden");
  }

  function showDetailView() {
    listView.classList.add("hidden");
    detailView.classList.remove("hidden");
    navEventsBtn.classList.remove("hidden");
  }

  // Load & Render Events List
  async function loadEvents() {
    try {
      state.events = await apiRequest("/api/events");
      renderEventsList();
    } catch (err) {
      showToast(err.message || "Failed to load events.", "error");
    }
  }

  function getFilteredEvents() {
    const q = state.search.trim().toLowerCase();
    return state.events.filter((ev) => {
      if (state.filter === "open" && ev.is_full) return false;
      if (state.filter === "full" && !ev.is_full) return false;
      if (!q) return true;
      return (
        ev.title.toLowerCase().includes(q) ||
        ev.location.toLowerCase().includes(q) ||
        ev.description.toLowerCase().includes(q)
      );
    });
  }

  function renderEventsList() {
    const total = state.events.length;
    const totalGoing = state.events.reduce((sum, ev) => sum + ev.yes_count, 0);
    overallStats.textContent = `${total} event${total === 1 ? "" : "s"} · ${totalGoing} total RSVP${totalGoing === 1 ? "" : "s"}`;

    const filtered = getFilteredEvents();
    eventsGrid.innerHTML = "";

    if (filtered.length === 0) {
      eventsEmpty.classList.remove("hidden");
      eventsEmptyText.textContent =
        state.events.length === 0
          ? "Create your first event to start collecting RSVPs."
          : "No events match your current search or filter.";
      return;
    }

    eventsEmpty.classList.add("hidden");

    for (const ev of filtered) {
      const pct = Math.min(100, Math.round((ev.yes_count / ev.capacity) * 100));
      const badgeClass = ev.is_full ? "badge-full" : "badge-open";
      const badgeText = ev.is_full
        ? "Event full"
        : `${ev.spots_remaining} spot${ev.spots_remaining === 1 ? "" : "s"} left`;

      const card = document.createElement("article");
      card.className = "event-card";
      card.innerHTML = `
        <div class="event-card-top">
          <span class="badge ${badgeClass}">${escapeHtml(badgeText)}</span>
          <span class="event-date-chip">${escapeHtml(formatDateTime(ev.date_time))}</span>
        </div>
        <h2 class="event-title" data-action="view">${escapeHtml(ev.title)}</h2>
        <div class="event-meta">&#128205; ${escapeHtml(ev.location)}</div>
        <p class="event-desc">${escapeHtml(ev.description)}</p>
        <div class="capacity-box">
          <div class="capacity-header">
            <span class="capacity-label">${ev.yes_count} / ${ev.capacity} going</span>
            <span class="capacity-sub">${ev.no_count} declined</span>
          </div>
          <div class="progress-track">
            <div class="progress-fill ${ev.is_full ? "full" : ""}" style="width: ${pct}%"></div>
          </div>
        </div>
        <div class="event-card-actions">
          <button type="button" class="btn btn-primary btn-sm" data-action="view">
            ${ev.is_full ? "View Details" : "View & RSVP"}
          </button>
          <div class="event-card-secondary">
            <button type="button" class="btn btn-secondary btn-sm" data-action="edit">Edit</button>
            <button type="button" class="btn btn-danger-outline btn-sm" data-action="delete">Delete</button>
          </div>
        </div>
      `;

      card.querySelectorAll('[data-action="view"]').forEach((el) => {
        el.addEventListener("click", () => navigateTo(`#event/${ev.id}`));
      });
      card.querySelector('[data-action="edit"]').addEventListener("click", () => {
        openEventModal(ev);
      });
      card.querySelector('[data-action="delete"]').addEventListener("click", () => {
        openDeleteModal(ev);
      });

      eventsGrid.appendChild(card);
    }
  }

  // Event Detail & RSVP View
  async function refreshEventDetail(eventId) {
    const detail = await apiRequest(`/api/events/${eventId}`);
    state.currentEvent = detail;
    renderEventDetail();
    return detail;
  }

  async function openEventDetail(eventId) {
    try {
      const detail = await apiRequest(`/api/events/${eventId}`);
      state.currentEvent = detail;
      state.rsvpFilter = "all";
      updateRsvpFilterUI();
      clearRsvpErrors();
      rsvpForm.reset();
      if (detail.is_full) {
        rsvpNoRadio.checked = true;
      } else {
        rsvpYesRadio.checked = true;
      }
      showDetailView();
      renderEventDetail();
    } catch (err) {
      showToast(err.message || "Event not found.", "error");
      navigateTo("#events");
    }
  }

  function renderEventDetail() {
    const ev = state.currentEvent;
    if (!ev) return;

    const pct = Math.min(100, Math.round((ev.yes_count / ev.capacity) * 100));

    detailStatusBadge.className = `badge ${ev.is_full ? "badge-full" : "badge-open"}`;
    detailStatusBadge.textContent = ev.is_full ? "Event full" : "Spots available";
    detailDatetimePill.textContent = formatDateTime(ev.date_time);
    detailTitle.textContent = ev.title;
    detailLocation.textContent = `Location: ${ev.location}`;
    detailDescription.textContent = ev.description;

    detailCapacityText.textContent = `${ev.yes_count} / ${ev.capacity} going`;
    detailSpotsText.textContent = ev.is_full
      ? "Event full (0 spots remaining)"
      : `${ev.spots_remaining} spot${ev.spots_remaining === 1 ? "" : "s"} remaining`;
    detailProgressFill.style.width = `${pct}%`;
    detailProgressFill.classList.toggle("full", ev.is_full);

    // Keep "Yes" selectable on full events so existing "Yes" attendees can update
    rsvpYesRadio.disabled = false;
    choiceYesLabel.classList.remove("disabled");
    if (ev.is_full) {
      rsvpFullBanner.classList.remove("hidden");
      choiceYesSub.textContent = "Event full - existing 'Yes' updates only";
    } else {
      rsvpFullBanner.classList.add("hidden");
      choiceYesSub.textContent = `${ev.spots_remaining} spot${ev.spots_remaining === 1 ? "" : "s"} left`;
    }
    syncChoiceCards();
    renderAttendeesList();
  }

  function syncChoiceCards() {
    choiceYesLabel.classList.toggle("selected", rsvpYesRadio.checked);
    choiceNoLabel.classList.toggle("selected", rsvpNoRadio.checked);
  }

  function updateRsvpFilterUI() {
    rsvpFilterButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.rsvpFilter === state.rsvpFilter);
    });
  }

  function renderAttendeesList() {
    const ev = state.currentEvent;
    if (!ev) return;

    attendeesSummary.textContent = `${ev.yes_count} going · ${ev.no_count} can't make it`;

    const filtered = ev.rsvps.filter((r) => {
      if (state.rsvpFilter === "all") return true;
      return r.status === state.rsvpFilter;
    });

    attendeesList.innerHTML = "";
    if (filtered.length === 0) {
      attendeesEmpty.classList.remove("hidden");
      attendeesEmpty.textContent =
        ev.rsvps.length === 0
          ? "No RSVPs yet. Be the first to respond!"
          : "No responses in this category.";
      return;
    }

    attendeesEmpty.classList.add("hidden");

    for (const rsvp of filtered) {
      const li = document.createElement("li");
      li.className = "attendee-item";
      const isYes = rsvp.status === "yes";
      li.innerHTML = `
        <div class="attendee-info">
          <div class="attendee-name">${escapeHtml(rsvp.name)}</div>
          <div class="attendee-email">${escapeHtml(rsvp.email)}</div>
        </div>
        <div class="attendee-right">
          <span class="badge ${isYes ? "badge-open" : "badge-neutral"}">
            ${isYes ? "Going" : "Can't go"}
          </span>
          <button type="button" class="btn btn-ghost btn-sm" title="Remove RSVP" aria-label="Remove RSVP for ${escapeHtml(rsvp.name)}">
            &times;
          </button>
        </div>
      `;

      li.querySelector("button").addEventListener("click", () => {
        openDeleteRsvpModal(ev.id, rsvp);
      });

      attendeesList.appendChild(li);
    }
  }

  // RSVP Form Validation & Submission
  function clearRsvpErrors() {
    rsvpFormAlert.classList.add("hidden");
    rsvpFormAlert.textContent = "";
    [rsvpNameInput, rsvpEmailInput].forEach((el) => el.classList.remove("input-error"));
    ["err-rsvp-name", "err-rsvp-email", "err-rsvp-status"].forEach((id) => {
      document.getElementById(id).textContent = "";
    });
  }

  function setRsvpFieldError(field, message) {
    const errEl = document.getElementById(`err-rsvp-${field}`);
    if (errEl) errEl.textContent = message;
    if (field === "name") rsvpNameInput.classList.add("input-error");
    if (field === "email") rsvpEmailInput.classList.add("input-error");
  }

  rsvpForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.currentEvent) return;
    clearRsvpErrors();

    const name = rsvpNameInput.value.trim();
    const email = rsvpEmailInput.value.trim();
    const status = rsvpYesRadio.checked ? "yes" : rsvpNoRadio.checked ? "no" : "";

    let hasError = false;
    if (!name) {
      setRsvpFieldError("name", "Please enter your name.");
      hasError = true;
    }
    if (!email) {
      setRsvpFieldError("email", "Please enter your email address.");
      hasError = true;
    } else if (!isValidEmail(email)) {
      setRsvpFieldError("email", "Please enter a valid email address (e.g., alex@example.com).");
      hasError = true;
    }
    if (!status) {
      setRsvpFieldError("status", "Please choose Yes or No.");
      hasError = true;
    }

    if (hasError) return;

    rsvpSubmitBtn.disabled = true;
    rsvpSubmitBtn.textContent = "Submitting...";

    try {
      const result = await apiRequest(`/api/events/${state.currentEvent.id}/rsvps`, {
        method: "POST",
        body: JSON.stringify({ name, email, status }),
      });

      state.currentEvent = result.event;
      rsvpForm.reset();
      if (result.event.is_full) {
        rsvpNoRadio.checked = true;
      } else {
        rsvpYesRadio.checked = true;
      }
      renderEventDetail();
      showToast(result.message || "RSVP saved!");
    } catch (err) {
      if (err.errors && Object.keys(err.errors).length > 0) {
        Object.entries(err.errors).forEach(([field, msg]) => {
          setRsvpFieldError(field, msg);
        });
      }
      rsvpFormAlert.textContent = err.message || "Could not submit RSVP.";
      rsvpFormAlert.classList.remove("hidden");
      if (err.status === 409) {
        try {
          await refreshEventDetail(state.currentEvent.id);
        } catch (_) {
          // Keep the 409 alert visible even if background refresh fails
        }
      }
    } finally {
      rsvpSubmitBtn.disabled = false;
      rsvpSubmitBtn.textContent = "Submit RSVP";
    }
  });

  // Create / Edit Event Modal
  function clearEventErrors() {
    eventFormAlert.classList.add("hidden");
    eventFormAlert.textContent = "";
    [
      eventTitleInput,
      eventDatetimeInput,
      eventCapacityInput,
      eventLocationInput,
      eventDescriptionInput,
    ].forEach((el) => el.classList.remove("input-error"));

    [
      "err-event-title",
      "err-event-date_time",
      "err-event-capacity",
      "err-event-location",
      "err-event-description",
    ].forEach((id) => {
      document.getElementById(id).textContent = "";
    });
  }

  function setEventFieldError(field, message) {
    const errEl = document.getElementById(`err-event-${field}`);
    if (errEl) errEl.textContent = message;
    const inputMap = {
      title: eventTitleInput,
      date_time: eventDatetimeInput,
      capacity: eventCapacityInput,
      location: eventLocationInput,
      description: eventDescriptionInput,
    };
    if (inputMap[field]) inputMap[field].classList.add("input-error");
  }

  function openEventModal(eventToEdit = null) {
    clearEventErrors();
    if (eventToEdit) {
      eventModalTitle.textContent = "Edit Event";
      saveEventBtn.textContent = "Save Changes";
      eventIdInput.value = String(eventToEdit.id);
      eventTitleInput.value = eventToEdit.title;
      eventDatetimeInput.value = toDatetimeLocalValue(eventToEdit.date_time);
      eventCapacityInput.value = String(eventToEdit.capacity);
      eventLocationInput.value = eventToEdit.location;
      eventDescriptionInput.value = eventToEdit.description;
    } else {
      eventModalTitle.textContent = "Create Event";
      saveEventBtn.textContent = "Create Event";
      eventIdInput.value = "";
      eventForm.reset();
      eventDatetimeInput.value = defaultDatetimeLocalValue();
      eventCapacityInput.value = "20";
    }
    eventModal.classList.remove("hidden");
    eventTitleInput.focus();
  }

  function closeEventModal() {
    eventModal.classList.add("hidden");
  }

  eventForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearEventErrors();

    const editingId = eventIdInput.value ? Number(eventIdInput.value) : null;
    const title = eventTitleInput.value.trim();
    const date_time = eventDatetimeInput.value.trim();
    const capacityRaw = eventCapacityInput.value.trim();
    const capacity = Number(capacityRaw);
    const location = eventLocationInput.value.trim();
    const description = eventDescriptionInput.value.trim();

    let hasError = false;
    if (!title) {
      setEventFieldError("title", "Title is required.");
      hasError = true;
    }
    if (!date_time) {
      setEventFieldError("date_time", "Date & time is required.");
      hasError = true;
    }
    if (!capacityRaw || !Number.isInteger(capacity) || capacity < 1) {
      setEventFieldError("capacity", "Capacity must be a whole number of at least 1.");
      hasError = true;
    }
    if (!location) {
      setEventFieldError("location", "Location is required.");
      hasError = true;
    }
    if (!description) {
      setEventFieldError("description", "Description is required.");
      hasError = true;
    }

    if (hasError) return;

    saveEventBtn.disabled = true;
    saveEventBtn.textContent = editingId ? "Saving..." : "Creating...";

    try {
      const payload = { title, date_time, capacity, location, description };
      if (editingId) {
        await apiRequest(`/api/events/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        closeEventModal();
        showToast("Event updated!");
        if (state.currentEvent && state.currentEvent.id === editingId) {
          await openEventDetail(editingId);
        } else {
          await loadEvents();
        }
      } else {
        const created = await apiRequest("/api/events", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        closeEventModal();
        showToast("Event created!");
        navigateTo(`#event/${created.id}`);
      }
    } catch (err) {
      if (err.errors && Object.keys(err.errors).length > 0) {
        Object.entries(err.errors).forEach(([field, msg]) => {
          setEventFieldError(field, msg);
        });
      }
      eventFormAlert.textContent = err.message || "Could not save event.";
      eventFormAlert.classList.remove("hidden");
    } finally {
      saveEventBtn.disabled = false;
      saveEventBtn.textContent = editingId ? "Save Changes" : "Create Event";
    }
  });

  // Delete Modal
  function openDeleteModal(ev) {
    state.pendingDelete = { type: "event", item: ev };
    deleteModalTitle.textContent = "Delete Event";
    deleteModalBody.innerHTML =
      `Are you sure you want to delete <strong>${escapeHtml(ev.title)}</strong>? ` +
      `This will also remove all associated RSVPs and cannot be undone.`;
    confirmDeleteBtn.textContent = "Delete Event";
    deleteModal.classList.remove("hidden");
  }

  function openDeleteRsvpModal(eventId, rsvp) {
    state.pendingDelete = { type: "rsvp", eventId, item: rsvp };
    deleteModalTitle.textContent = "Remove RSVP";
    deleteModalBody.innerHTML =
      `Are you sure you want to remove the RSVP for <strong>${escapeHtml(rsvp.name)}</strong> ` +
      `(${escapeHtml(rsvp.email)})?`;
    confirmDeleteBtn.textContent = "Remove RSVP";
    deleteModal.classList.remove("hidden");
  }

  function closeDeleteModal() {
    state.pendingDelete = null;
    deleteModal.classList.add("hidden");
  }

  confirmDeleteBtn.addEventListener("click", async () => {
    const pending = state.pendingDelete;
    if (!pending) return;

    const defaultLabel = pending.type === "rsvp" ? "Remove RSVP" : "Delete Event";
    confirmDeleteBtn.disabled = true;
    confirmDeleteBtn.textContent = pending.type === "rsvp" ? "Removing..." : "Deleting...";
    try {
      if (pending.type === "rsvp") {
        await apiRequest(`/api/events/${pending.eventId}/rsvps/${pending.item.id}`, {
          method: "DELETE",
        });
        closeDeleteModal();
        showToast(`Removed RSVP for ${pending.item.name}.`);
        await refreshEventDetail(pending.eventId);
      } else {
        const ev = pending.item;
        await apiRequest(`/api/events/${ev.id}`, { method: "DELETE" });
        closeDeleteModal();
        showToast(`Deleted "${ev.title}".`);
        if (state.currentEvent && state.currentEvent.id === ev.id) {
          navigateTo("#events");
        } else {
          await loadEvents();
        }
      }
    } catch (err) {
      showToast(err.message || "Could not complete deletion.", "error");
    } finally {
      confirmDeleteBtn.disabled = false;
      confirmDeleteBtn.textContent = defaultLabel;
    }
  });

  // Event Listeners
  brandLink.addEventListener("click", (e) => {
    e.preventDefault();
    navigateTo("#events");
  });
  navEventsBtn.addEventListener("click", () => navigateTo("#events"));
  backToListBtn.addEventListener("click", () => navigateTo("#events"));

  openCreateBtn.addEventListener("click", () => openEventModal(null));
  emptyCreateBtn.addEventListener("click", () => openEventModal(null));

  detailEditBtn.addEventListener("click", () => {
    if (state.currentEvent) openEventModal(state.currentEvent);
  });
  detailDeleteBtn.addEventListener("click", () => {
    if (state.currentEvent) openDeleteModal(state.currentEvent);
  });

  searchInput.addEventListener("input", (e) => {
    state.search = e.target.value;
    renderEventsList();
  });

  filterPills.forEach((pill) => {
    pill.addEventListener("click", () => {
      state.filter = pill.dataset.filter;
      filterPills.forEach((p) => p.classList.toggle("active", p === pill));
      renderEventsList();
    });
  });

  rsvpFilterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.rsvpFilter = btn.dataset.rsvpFilter;
      updateRsvpFilterUI();
      renderAttendeesList();
    });
  });

  [rsvpYesRadio, rsvpNoRadio].forEach((radio) => {
    radio.addEventListener("change", syncChoiceCards);
  });

  closeEventModalBtn.addEventListener("click", closeEventModal);
  cancelEventModalBtn.addEventListener("click", closeEventModal);
  eventModal.addEventListener("click", (e) => {
    if (e.target === eventModal) closeEventModal();
  });

  closeDeleteModalBtn.addEventListener("click", closeDeleteModal);
  cancelDeleteModalBtn.addEventListener("click", closeDeleteModal);
  deleteModal.addEventListener("click", (e) => {
    if (e.target === deleteModal) closeDeleteModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!eventModal.classList.contains("hidden")) closeEventModal();
      if (!deleteModal.classList.contains("hidden")) closeDeleteModal();
    }
  });

  window.addEventListener("hashchange", handleRoute);
  handleRoute();
})();
