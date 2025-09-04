<?php
/**
 * @package     Joomla.Site
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Site\Model;

\defined('_JEXEC') or die;

use Joomla\CMS\Factory;
use Joomla\CMS\MVC\Model\BaseDatabaseModel;
use Joomla\CMS\Language\Text;
use Joomla\Database\ParameterType;

/**
 * Model for handling petition form data.
 */
class FormModel extends BaseDatabaseModel
{
    public function getRecipients()
    {
        $db = $this->getDatabase();
        $query = $db->getQuery(true)
            ->select('id, name, email, chamber, district')
            ->from($db->quoteName('#__mipetition_recipients'))
            ->order('name');
        $db->setQuery($query);

        return $db->loadObjectList();
    }

    public function storeSignature($data)
    {
        // Validate required fields
        if (empty($data['name']) || empty($data['email']) || empty($data['recipient'])) {
            return false;
        }

        // Validate email format
        if (!filter_var($data['email'], FILTER_VALIDATE_EMAIL)) {
            return false;
        }

        $db = $this->getDatabase();
        $recipientId = (int) $data['recipient'];

        // Get recipient email with parameter binding
        $query = $db->getQuery(true)
            ->select('email')
            ->from($db->quoteName('#__mipetition_recipients'))
            ->where('id = :id')
            ->bind(':id', $recipientId, ParameterType::INTEGER);
        $db->setQuery($query);
        $recipientEmail = $db->loadResult();

        if (!$recipientEmail) {
            return false;
        }

        // Insert signature with parameter binding
        $columns = ['name', 'email', 'address', 'city', 'zip', 'recipient_id', 'message', 'created'];
        $query = $db->getQuery(true)
            ->insert($db->quoteName('#__mipetition_signatures'))
            ->columns($db->quoteName($columns))
            ->bind(':name', $data['name'])
            ->bind(':email', $data['email'])
            ->bind(':address', $data['address'])
            ->bind(':city', $data['city'])
            ->bind(':zip', $data['zip'])
            ->bind(':recipient_id', $recipientId, ParameterType::INTEGER)
            ->bind(':message', $data['message'])
            ->bind(':created', Factory::getDate()->toSql())
            ->values(':name, :email, :address, :city, :zip, :recipient_id, :message, :created');

        $db->setQuery($query);

        try {
            $db->execute();
        } catch (\Exception $e) {
            return false;
        }

        // Send email
        $this->sendEmail($recipientEmail, $data);

        return true;
    }

    private function sendEmail($recipientEmail, $data)
    {
        try {
            $mailer = Factory::getMailer();
            $mailer->addRecipient($recipientEmail);
            $mailer->setSubject(Text::_('COM_MIPETITION_EMAIL_SUBJECT'));
            $body = Text::sprintf(
                'COM_MIPETITION_EMAIL_BODY',
                $data['message'],
                $data['name'],
                $data['address'],
                $data['city'],
                $data['zip']
            );
            $mailer->setBody($body);
            $mailer->addReplyTo($data['email'], $data['name']);
            $mailer->isHtml(false);
            $mailer->send();
        } catch (\Exception $e) {
            // Log error but don't fail the request
            Factory::getApplication()->getLogger()->error('Failed to send petition email: ' . $e->getMessage());
        }
    }
}

