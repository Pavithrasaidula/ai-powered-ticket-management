
import { useState } from "react";
import {
  ArrowLeft,
  Paperclip,
  Send,
  X,
  FileText,
  User,
  Tag,
  AlertCircle,
} from "lucide-react";
import "../CreateTicket.css";

function CreateTicket({ onBack }) {
  const [formData, setFormData] = useState({
    subject: "",
    customerName: "",
    customerEmail: "",
    category: "",
    priority: "Medium",
    description: "",
  });

  const [attachment, setAttachment] = useState(null);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();

    alert("Ticket form submitted! Backend API connection will be added later.");

    console.log("Ticket Data:", formData);
    console.log("Attachment:", attachment);
  };

  return (
    <div className="create-ticket-page">
      <div className="create-ticket-heading">
        <div>
          <button className="back-to-tickets" onClick={onBack}>
            <ArrowLeft size={17} /> Back to Tickets
          </button>
          <h2>Create New Ticket</h2>
          <p>Fill in the details below to create a support ticket.</p>
        </div>
      </div>

      <form className="create-ticket-form" onSubmit={handleSubmit}>
        <div className="create-form-section">
          <div className="form-section-heading">
            <div className="form-section-icon">
              <FileText size={19} />
            </div>
            <div>
              <h3>Ticket Information</h3>
              <p>Enter the basic details of the support request.</p>
            </div>
          </div>

          <div className="create-form-group">
            <label>Ticket Subject <span>*</span></label>
            <input
              type="text"
              name="subject"
              placeholder="Enter a short description of the issue"
              value={formData.subject}
              onChange={handleChange}
              required
            />
          </div>

          <div className="create-form-row">
            <div className="create-form-group">
              <label>Category <span>*</span></label>
              <select
                name="category"
                value={formData.category}
                onChange={handleChange}
                required
              >
                <option value="">Select category</option>
                <option value="Technical Support">Technical Support</option>
                <option value="Billing">Billing</option>
                <option value="Account">Account</option>
                <option value="General Inquiry">General Inquiry</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div className="create-form-group">
              <label>Priority <span>*</span></label>
              <select
                name="priority"
                value={formData.priority}
                onChange={handleChange}
                required
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
                <option value="Urgent">Urgent</option>
              </select>
            </div>
          </div>
        </div>

        <div className="create-form-section">
          <div className="form-section-heading">
            <div className="form-section-icon">
              <User size={19} />
            </div>
            <div>
              <h3>Customer Information</h3>
              <p>Provide the customer details associated with this ticket.</p>
            </div>
          </div>

          <div className="create-form-row">
            <div className="create-form-group">
              <label>Customer Name <span>*</span></label>
              <input
                type="text"
                name="customerName"
                placeholder="Enter customer name"
                value={formData.customerName}
                onChange={handleChange}
                required
              />
            </div>

            <div className="create-form-group">
              <label>Customer Email <span>*</span></label>
              <input
                type="email"
                name="customerEmail"
                placeholder="Enter customer email"
                value={formData.customerEmail}
                onChange={handleChange}
                required
              />
            </div>
          </div>
        </div>

        <div className="create-form-section">
          <div className="form-section-heading">
            <div className="form-section-icon">
              <Tag size={19} />
            </div>
            <div>
              <h3>Issue Description</h3>
              <p>Explain the issue in detail so the support team can help.</p>
            </div>
          </div>

          <div className="create-form-group">
            <label>Description <span>*</span></label>
            <textarea
              name="description"
              placeholder="Describe the issue, steps to reproduce it, and any relevant details..."
              rows="6"
              value={formData.description}
              onChange={handleChange}
              required
            />
          </div>

          <div className="create-form-group">
            <label>Attachment <small>(Optional)</small></label>
            <label className="ticket-upload-area">
              <Paperclip size={22} />
              <strong>Click to upload a file</strong>
              <span>Attach screenshots or documents (Max 10 MB)</span>
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.pdf,.doc,.docx"
                onChange={(e) => setAttachment(e.target.files[0] || null)}
              />
            </label>

            {attachment && (
              <div className="selected-attachment">
                <FileText size={17} />
                <span>{attachment.name}</span>
                <button
                  type="button"
                  onClick={() => setAttachment(null)}
                  aria-label="Remove attachment"
                >
                  <X size={16} />
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="create-ticket-note">
          <AlertCircle size={17} />
          <p>Fields marked with * are required. Please review the details before submitting.</p>
        </div>

        <div className="create-ticket-actions">
          <button type="button" className="cancel-ticket-btn" onClick={onBack}>
            Cancel
          </button>
          <button type="submit" className="submit-ticket-btn">
            <Send size={16} /> Create Ticket
          </button>
        </div>
      </form>
    </div>
  );
}

export default CreateTicket;
