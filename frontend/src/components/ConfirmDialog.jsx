import Button from './Button.jsx'
import Icon from './Icon.jsx'
import Modal from './Modal.jsx'

export default function ConfirmDialog({
  open,
  title,
  text,
  confirmLabel = 'Подтвердить',
  cancelLabel = 'Отмена',
  tone = 'danger',
  busy = false,
  onConfirm,
  onClose,
  children,
}) {
  return (
    <Modal
      open={open}
      onClose={busy ? () => {} : onClose}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            {cancelLabel}
          </Button>
          <Button
            variant={tone}
            onClick={onConfirm}
            loading={busy}
            data-testid="confirm-submit"
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="alert alert--info" style={{ marginBottom: children ? 16 : 0 }}>
        <Icon name="info" size={16} className="alert__icon" />
        <div className="alert__body">{text}</div>
      </div>
      {children}
    </Modal>
  )
}
